// ── Toast styles ───────────────────────────────────────────────────────────
(function injectStyles() {
  if (document.getElementById("rit-style")) return;
  const style = document.createElement("style");
  style.id = "rit-style";
  style.textContent = `
    #rit-toast {
      position: fixed;
      bottom: 28px;
      right: 28px;
      z-index: 2147483647;
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 12px 18px;
      border-radius: 10px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-size: 14px;
      font-weight: 500;
      color: #fff;
      box-shadow: 0 4px 20px rgba(0,0,0,0.25);
      opacity: 0;
      transform: translateY(12px);
      transition: opacity 0.22s ease, transform 0.22s ease;
      pointer-events: none;
      max-width: 340px;
    }
    #rit-toast.rit-show { opacity: 1; transform: translateY(0); }
    #rit-toast.rit-success { background: #1a8a4a; }
    #rit-toast.rit-error   { background: #c0392b; }
    #rit-toast .rit-icon   { font-size: 18px; flex-shrink: 0; }
  `;
  document.head.appendChild(style);
})();

let toastTimeout = null;

function showToast(type, message) {
  let toast = document.getElementById("rit-toast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "rit-toast";
    document.body.appendChild(toast);
  }
  toast.className = `rit-${type}`;
  toast.innerHTML = `<span class="rit-icon">${type === "success" ? "✓" : "✕"}</span><span>${message}</span>`;
  requestAnimationFrame(() => requestAnimationFrame(() => toast.classList.add("rit-show")));
  clearTimeout(toastTimeout);
  toastTimeout = setTimeout(() => toast.classList.remove("rit-show"), 3500);
}

// ── Toast messages from background ────────────────────────────────────────
window.addEventListener("message", (event) => {
  if (event.source !== window) return;
  if (!event.data || event.data.source !== "run-in-terminal") return;
  showToast(event.data.type, event.data.message);
});

// ── Report selection to background so it can pre-build submenus ────────────
let selectionTimer = null;

document.addEventListener("selectionchange", () => {
  clearTimeout(selectionTimer);
  selectionTimer = setTimeout(() => {
    const text = window.getSelection().toString().trim();
    chrome.runtime.sendMessage({ type: "selection-changed", text });
  }, 300); // debounce 300ms
});