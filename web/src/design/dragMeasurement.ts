/** Measurement guides live outside the editable artwork DOM and its exports. */
export function createDragMeasurement() {
  const output = document.createElement("output");
  output.className = "measure-hud";
  output.setAttribute("aria-hidden", "true");

  return {
    move(event: PointerEvent, x: number, y: number) {
      if (!output.isConnected) document.body.append(output);
      const frame = event.view?.frameElement?.getBoundingClientRect();
      const left = event.clientX + (frame?.left ?? 0);
      const top = event.clientY + (frame?.top ?? 0);
      output.style.left = Math.max(6, Math.min(innerWidth - 164, left + 14)) + "px";
      output.style.top = Math.max(6, Math.min(innerHeight - 39, top + 16)) + "px";
      output.textContent = "Δx " + Math.round(x) + "　Δy " + Math.round(y) + " px";
    },
    close() { output.remove(); },
  };
}
