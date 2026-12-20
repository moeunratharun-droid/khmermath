/**
 * Client-side image resizing & JPEG compression for Function Study exam photos.
 *
 * Scales dense multi-line exam photos down to a maximum 1600px longest edge
 * (`image/jpeg`, quality `0.85`) on an offscreen `<canvas>` so fine math
 * subscripts remain sharp while staying well below the 2.5 MB backend limit.
 */

export interface PreparedScanImage {
  dataUrl: string;
  base64: string;
  mimeType: "image/jpeg";
}

const MAX_LONGEST_EDGE_PX = 1600;
const JPEG_QUALITY = 0.85;

export function prepareFunctionStudyImage(
  file: File
): Promise<PreparedScanImage> {
  return new Promise((resolve, reject) => {
    const objectUrl = URL.createObjectURL(file);
    const img = new Image();

    img.onload = () => {
      URL.revokeObjectURL(objectUrl);
      try {
        const naturalW = img.naturalWidth || img.width;
        const naturalH = img.naturalHeight || img.height;
        const longest = Math.max(naturalW, naturalH, 1);
        const scale =
          longest > MAX_LONGEST_EDGE_PX ? MAX_LONGEST_EDGE_PX / longest : 1;

        const outW = Math.max(1, Math.round(naturalW * scale));
        const outH = Math.max(1, Math.round(naturalH * scale));

        const canvas = document.createElement("canvas");
        canvas.width = outW;
        canvas.height = outH;

        const ctx = canvas.getContext("2d");
        if (!ctx) {
          reject(new Error("Canvas 2D context unavailable"));
          return;
        }

        // Fill white backdrop so transparent PNG screenshots convert cleanly to JPEG
        ctx.fillStyle = "#FFFFFF";
        ctx.fillRect(0, 0, outW, outH);
        ctx.drawImage(img, 0, 0, outW, outH);

        const dataUrl = canvas.toDataURL("image/jpeg", JPEG_QUALITY);
        const base64 = dataUrl.replace(/^data:image\/jpeg;base64,/, "");

        resolve({
          dataUrl,
          base64,
          mimeType: "image/jpeg",
        });
      } catch (err) {
        reject(err);
      }
    };

    img.onerror = () => {
      URL.revokeObjectURL(objectUrl);
      reject(new Error("Image decode failed"));
    };

    img.src = objectUrl;
  });
}
