"use client";

import { useRef, type TouchEvent } from "react";
import {
  evaluateHorizontalSwipe,
  isSwipeExcludedElement,
  resolveNextTabIndex,
  type SwipeTargetLike,
} from "@/lib/swipeNavigation";

interface UseSwipeTabsOptions {
  currentIndex: number;
  totalTabs: number;
  onSelectIndex: (nextIndex: number) => void;
  disabled?: boolean;
  minDistancePx?: number;
  horizontalRatio?: number;
}

interface TouchOrigin {
  x: number;
  y: number;
  time: number;
}

/**
 * Lightweight, conflict-free touch swipe hook for switching underline method tabs.
 * Ignores multi-touch gestures, vertical scrolls, and touches starting inside
 * interactive/horizontally-scrollable elements (`svg`, `math-field`, `input`,
 * `data-swipe-ignore="true"`, and overflowing `overflow-x-auto` containers).
 */
export function useSwipeTabs({
  currentIndex,
  totalTabs,
  onSelectIndex,
  disabled = false,
  minDistancePx = 48,
  horizontalRatio = 1.5,
}: UseSwipeTabsOptions) {
  const originRef = useRef<TouchOrigin | null>(null);

  const onTouchStart = (e: TouchEvent<HTMLElement>) => {
    if (disabled || totalTabs < 2 || e.touches.length !== 1) {
      originRef.current = null;
      return;
    }

    const target = e.target as unknown as SwipeTargetLike | null;
    const currentTarget = e.currentTarget as unknown as SwipeTargetLike | null;
    if (isSwipeExcludedElement(target, currentTarget)) {
      originRef.current = null;
      return;
    }

    const touch = e.touches[0];
    originRef.current = {
      x: touch.clientX,
      y: touch.clientY,
      time: Date.now(),
    };
  };

  const onTouchCancel = () => {
    originRef.current = null;
  };

  const onTouchEnd = (e: TouchEvent<HTMLElement>) => {
    const origin = originRef.current;
    originRef.current = null;
    if (!origin || disabled || totalTabs < 2 || e.changedTouches.length === 0) {
      return;
    }

    const touch = e.changedTouches[0];
    const dx = touch.clientX - origin.x;
    const dy = touch.clientY - origin.y;
    const durationMs = Date.now() - origin.time;

    const direction = evaluateHorizontalSwipe(dx, dy, {
      minDistancePx,
      horizontalRatio,
      durationMs,
    });
    if (!direction) return;

    const nextIndex = resolveNextTabIndex(currentIndex, totalTabs, direction);
    if (nextIndex !== null) {
      e.stopPropagation();
      onSelectIndex(nextIndex);
    }
  };

  return {
    onTouchStart,
    onTouchEnd,
    onTouchCancel,
  };
}
