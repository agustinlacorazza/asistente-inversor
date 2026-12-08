// Aplica el tema guardado antes de dibujar la página, para que no parpadee.
try { const t = localStorage.getItem("tema"); if (t) document.documentElement.dataset.theme = t; } catch (e) { /* sin almacenamiento */ }
