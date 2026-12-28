/** Longest side of a stored receipt: small print stays readable. */
const RECEIPT_PIXELS = 1280;
/** What a photo is shrunk to. The API refuses above 300 kB. */
export const RECEIPT_BYTES = 200_000;

/** Redraws a picked photo as a JPEG of about 200 kB. */
export async function receiptPhoto(file: Blob): Promise<Blob> {
  const image = await createImageBitmap(file);
  let scale = Math.min(1, RECEIPT_PIXELS / Math.max(image.width, image.height));
  const canvas = document.createElement('canvas');
  for (;;) {
    canvas.width = Math.max(1, Math.round(image.width * scale));
    canvas.height = Math.max(1, Math.round(image.height * scale));
    const context = canvas.getContext('2d')!;
    // JPEG has no transparency: a see-through picture would turn black.
    context.fillStyle = '#fff';
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob>((done, fail) =>
      canvas.toBlob((b) => (b ? done(b) : fail(new Error('no picture'))), 'image/jpeg', 0.7));
    if (blob.size <= RECEIPT_BYTES) return blob;
    scale *= 0.8;
  }
}
