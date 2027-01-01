/** Measurement guides live outside the editable artwork DOM and its exports. */
export function createDragMeasurement() {
  const output = document.createElement("output");
  output.className = "measure-hud";
  output.setAttribute("aria-hidden", "true");

  return {
    move(event: PointerEvent, x: number, y: number) {
      if (!output.isConnected) document.body.append(output);
      const frameEl = event.view?.frameElement instanceof HTMLElement ? event.view.frameElement : null;
      const frame = frameEl?.getBoundingClientRect();
      const sx = frame && frameEl && frameEl.offsetWidth > 0 ? frame.width / frameEl.offsetWidth : 1;
      const sy = frame && frameEl && frameEl.offsetHeight > 0 ? frame.height / frameEl.offsetHeight : 1;
      const left = event.clientX * sx + (frame?.left ?? 0);
      const top = event.clientY * sy + (frame?.top ?? 0);
      output.style.left = Math.max(6, Math.min(innerWidth - 164, left + 14)) + "px";
      output.style.top = Math.max(6, Math.min(innerHeight - 39, top + 16)) + "px";
      output.textContent = "Δx " + Math.round(x) + "　Δy " + Math.round(y) + " px";
    },
    close() { output.remove(); },
  };
}
