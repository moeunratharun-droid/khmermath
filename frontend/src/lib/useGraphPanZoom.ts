"use client";

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type PointerEvent as ReactPointerEvent,
  type RefObject,
} from "react";
import {
  MAX_VIEWPORT_SPAN,
  MIN_VIEWPORT_SPAN,
  panViewportByDelta,
  zoomViewportAroundPoint,
  type GraphViewport,
} from "@/lib/graphViewport";

interface PlotBounds {
  svgWidth: number;
  svgHeight: number;
  padLeft: number;
  padRight: number;
  padTop: number;
  padBottom: number;
}

interface UseGraphPanZoomOptions {
  svgRef: RefObject<SVGSVGElement | null>;
  initialViewport: GraphViewport;
  bounds: PlotBounds;
  lockAspectRatio?: number;
}

interface PointerPos {
  x: number;
  y: number;
}

function viewportKey(vp: GraphViewport): string {
  return `${vp.xMin.toFixed(5)}:${vp.xMax.toFixed(5)}:${vp.yMin.toFixed(5)}:${vp.yMax.toFixed(5)}`;
}

/**
 * Shared interactive pan/zoom controller for SVG coordinate graphs:
 * - Desktop: cursor-anchored wheel zoom + click-and-drag pan
 * - Mobile (iOS Safari): two-finger pinch-to-zoom + single-finger drag pan
 * - Programmatic `+`, `-`, and `Reset` actions
 */
export function useGraphPanZoom({
  svgRef,
  initialViewport,
  bounds,
  lockAspectRatio,
}: UseGraphPanZoomOptions) {
  const baseKey = viewportKey(initialViewport);
  const [customState, setCustomState] = useState<{
    baseKey: string;
    viewport: GraphViewport;
  } | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const viewport =
    customState && customState.baseKey === baseKey
      ? customState.viewport
      : initialViewport;
  const isModified = customState !== null && customState.baseKey === baseKey;

  const viewportRef = useRef<GraphViewport>(viewport);
  useEffect(() => {
    viewportRef.current = viewport;
  }, [viewport]);

  const pointersRef = useRef<Map<number, PointerPos>>(new Map());
  const pinchRef = useRef<{
    distance: number;
    midX: number;
    midY: number;
  } | null>(null);

  const plotW = bounds.svgWidth - bounds.padLeft - bounds.padRight;
  const plotH = bounds.svgHeight - bounds.padTop - bounds.padBottom;

  const clientToData = useCallback(
    (clientX: number, clientY: number, vp: GraphViewport) => {
      const svg = svgRef.current;
      if (!svg) {
        return {
          x: (vp.xMin + vp.xMax) / 2,
          y: (vp.yMin + vp.yMax) / 2,
        };
      }
      const rect = svg.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) {
        return {
          x: (vp.xMin + vp.xMax) / 2,
          y: (vp.yMin + vp.yMax) / 2,
        };
      }
      const svgX = ((clientX - rect.left) / rect.width) * bounds.svgWidth;
      const svgY = ((clientY - rect.top) / rect.height) * bounds.svgHeight;
      const u = (svgX - bounds.padLeft) / (plotW || 1);
      const v = (svgY - bounds.padTop) / (plotH || 1);
      return {
        x: vp.xMin + u * (vp.xMax - vp.xMin),
        y: vp.yMax - v * (vp.yMax - vp.yMin),
      };
    },
    [bounds.padLeft, bounds.padTop, bounds.svgHeight, bounds.svgWidth, plotH, plotW, svgRef]
  );

  const commitViewport = useCallback(
    (next: GraphViewport) => {
      viewportRef.current = next;
      setCustomState({ baseKey, viewport: next });
    },
    [baseKey]
  );

  // Non-passive wheel listener so mouse-wheel zooms smoothly without scrolling the page
  useEffect(() => {
    const svg = svgRef.current;
    if (!svg) return undefined;

    const handleWheel = (event: WheelEvent) => {
      event.preventDefault();
      const current = viewportRef.current;
      const anchor = clientToData(event.clientX, event.clientY, current);
      const factor = event.deltaY < 0 ? 0.85 : 1 / 0.85;
      const next = zoomViewportAroundPoint(current, factor, anchor.x, anchor.y, {
        minSpan: MIN_VIEWPORT_SPAN,
        maxSpan: MAX_VIEWPORT_SPAN,
        lockAspectRatio,
      });
      commitViewport(next);
    };

    svg.addEventListener("wheel", handleWheel, { passive: false });
    return () => {
      svg.removeEventListener("wheel", handleWheel);
    };
  }, [clientToData, commitViewport, lockAspectRatio, svgRef]);

  const handlePointerDown = useCallback(
    (event: ReactPointerEvent<SVGSVGElement>) => {
      // Only primary mouse button for mouse pointers
      if (event.pointerType === "mouse" && event.button !== 0) return;
      event.currentTarget.setPointerCapture(event.pointerId);
      pointersRef.current.set(event.pointerId, {
        x: event.clientX,
        y: event.clientY,
      });

      if (pointersRef.current.size === 1) {
        setIsDragging(true);
        pinchRef.current = null;
      } else if (pointersRef.current.size === 2) {
        const pts = Array.from(pointersRef.current.values());
        const dist = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y);
        pinchRef.current = {
          distance: Math.max(dist, 1),
          midX: (pts[0].x + pts[1].x) / 2,
          midY: (pts[0].y + pts[1].y) / 2,
        };
      }
    },
    []
  );

  const handlePointerMove = useCallback(
    (event: ReactPointerEvent<SVGSVGElement>) => {
      const prev = pointersRef.current.get(event.pointerId);
      if (!prev) return;

      const svg = svgRef.current;
      if (!svg) return;
      const rect = svg.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) return;

      pointersRef.current.set(event.pointerId, {
        x: event.clientX,
        y: event.clientY,
      });

      const current = viewportRef.current;
      const scaleX = (bounds.svgWidth / rect.width) * ((current.xMax - current.xMin) / (plotW || 1));
      const scaleY = (bounds.svgHeight / rect.height) * ((current.yMax - current.yMin) / (plotH || 1));

      if (pointersRef.current.size === 1) {
        const dxPx = event.clientX - prev.x;
        const dyPx = event.clientY - prev.y;
        const next = panViewportByDelta(current, -dxPx * scaleX, dyPx * scaleY);
        commitViewport(next);
        return;
      }

      if (pointersRef.current.size === 2 && pinchRef.current) {
        const pts = Array.from(pointersRef.current.values());
        const newDist = Math.max(
          Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y),
          1
        );
        const newMidX = (pts[0].x + pts[1].x) / 2;
        const newMidY = (pts[0].y + pts[1].y) / 2;

        // 1. Pan by midpoint translation
        const dxMid = newMidX - pinchRef.current.midX;
        const dyMid = newMidY - pinchRef.current.midY;
        const panned = panViewportByDelta(current, -dxMid * scaleX, dyMid * scaleY);

        // 2. Zoom anchored at current pinch midpoint
        const factor = pinchRef.current.distance / newDist;
        const anchor = clientToData(newMidX, newMidY, panned);
        const zoomed = zoomViewportAroundPoint(panned, factor, anchor.x, anchor.y, {
          minSpan: MIN_VIEWPORT_SPAN,
          maxSpan: MAX_VIEWPORT_SPAN,
          lockAspectRatio,
        });

        pinchRef.current = {
          distance: newDist,
          midX: newMidX,
          midY: newMidY,
        };
        commitViewport(zoomed);
      }
    },
    [bounds.svgHeight, bounds.svgWidth, clientToData, commitViewport, lockAspectRatio, plotH, plotW, svgRef]
  );

  const handlePointerUpOrCancel = useCallback(
    (event: ReactPointerEvent<SVGSVGElement>) => {
      pointersRef.current.delete(event.pointerId);
      if (pointersRef.current.size < 2) {
        pinchRef.current = null;
      }
      if (pointersRef.current.size === 0) {
        setIsDragging(false);
      }
    },
    []
  );

  const zoomBy = useCallback(
    (factor: number) => {
      const current = viewportRef.current;
      const cx = (current.xMin + current.xMax) / 2;
      const cy = (current.yMin + current.yMax) / 2;
      const next = zoomViewportAroundPoint(current, factor, cx, cy, {
        minSpan: MIN_VIEWPORT_SPAN,
        maxSpan: MAX_VIEWPORT_SPAN,
        lockAspectRatio,
      });
      commitViewport(next);
    },
    [commitViewport, lockAspectRatio]
  );

  const zoomIn = useCallback(() => zoomBy(0.75), [zoomBy]);
  const zoomOut = useCallback(() => zoomBy(1 / 0.75), [zoomBy]);
  const reset = useCallback(() => {
    viewportRef.current = initialViewport;
    setCustomState(null);
  }, [initialViewport]);

  return {
    viewport,
    isDragging,
    isModified,
    zoomIn,
    zoomOut,
    reset,
    pointerHandlers: {
      onPointerDown: handlePointerDown,
      onPointerMove: handlePointerMove,
      onPointerUp: handlePointerUpOrCancel,
      onPointerCancel: handlePointerUpOrCancel,
    },
  };
}
