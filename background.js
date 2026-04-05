const NATIVE_HOST = "com.select.runterminal";
const ROOT_MENU_ID = "run-in-terminal";
const SUDO_STORAGE_KEY = "pendingSudoCommand";

// ── Native messaging ───────────────────────────────────────────────────────
function sendNative(payload) {
  return new Promise((resolve, reject) => {
    chrome.runtime.sendNativeMessage(NATIVE_HOST, payload, (response) => {
      if (chrome.runtime.lastError) reject(chrome.runtime.lastError.message);
      else resolve(response);
    });
  });
}

// ── Toast ──────────────────────────────────────────────────────────────────
async function notifyTab(tabId, type, message) {
  try {
    await chrome.scripting.executeScript({
      target: { tabId },
      func: (type, message) => {
        window.postMessage({ source: "run-in-terminal", type, message }, "*");
      },
      args: [type, message]
    });
  } catch (_) {}
}

// ── Sudo detection ─────────────────────────────────────────────────────────
function requiresElevation(command) {
  return /^\s*(sudo|su)\s/i.test(command) ||
    /\b(net\s+(start|stop|user|localgroup)|sc\s+(start|stop|create|delete)|reg\s+(add|delete|import)|runas)\b/i.test(command);
}

// ── Execute ────────────────────────────────────────────────────────────────
async function executeCommand(command, tabId, terminalId = null, password = null) {
  try {
    const payload = { command };
    if (terminalId) payload.terminalId = terminalId;
    if (password)   payload.password = password;
    const response = await sendNative(payload);
    if (response && response.status === "executed") {
      await notifyTab(tabId, "success", "Command sent to terminal.");
    } else {
      await notifyTab(tabId, "error", (response && response.message) || "Unknown error.");
    }
  } catch (err) {
    await notifyTab(tabId, "error", `Native host error: ${err}`);
  }
}

// ── Menu building ──────────────────────────────────────────────────────────
// We keep a persistent set of submenus (one per free terminal).
// They are rebuilt every POLL_INTERVAL ms so the menu is always current.
const POLL_INTERVAL = 3000; // refresh terminal list every 3 seconds
let cachedFreeTerminals = [];
let submenuIds = [];

function clearSubmenus(callback) {
  if (submenuIds.length === 0) { if (callback) callback(); return; }
  let done = 0;
  for (const id of submenuIds) {
    chrome.contextMenus.remove(id, () => {
      void chrome.runtime.lastError; // suppress
      if (++done === submenuIds.length) {
        submenuIds = [];
        if (callback) callback();
      }
    });
  }
}

function rebuildSubmenus(freeTerminals) {
  clearSubmenus(() => {
    cachedFreeTerminals = freeTerminals;
    if (freeTerminals.length <= 1) return; // no arrow needed
    for (const t of freeTerminals) {
      const id = `terminal-${t.id}`;
      chrome.contextMenus.create({
        id,
        parentId: ROOT_MENU_ID,
        title: t.name && t.name !== "Terminal" ? t.name : `Terminal ${t.id}`,
        contexts: ["selection"]
      }, () => void chrome.runtime.lastError);
      submenuIds.push(id);
    }
  });
}

// Poll terminal list in background so submenus are always ready
async function pollTerminals() {
  try {
    const response = await sendNative({ action: "list_terminals" });
    const terminals = (response && response.terminals) ? response.terminals : [];
    const freeTerminals = terminals.filter(t => t.free);

    // Only rebuild if something changed
    const changed =
      freeTerminals.length !== cachedFreeTerminals.length ||
      freeTerminals.some((t, i) => t.id !== (cachedFreeTerminals[i] && cachedFreeTerminals[i].id));

    if (changed) rebuildSubmenus(freeTerminals);
  } catch (_) {}
}

// ── Init ───────────────────────────────────────────────────────────────────
function initMenu() {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: ROOT_MENU_ID,
      title: "Run in Terminal",
      contexts: ["selection"]
    }, () => {
      // Start polling immediately after root menu exists
      pollTerminals();
      setInterval(pollTerminals, POLL_INTERVAL);
    });
  });
}

chrome.runtime.onInstalled.addListener(initMenu);
chrome.runtime.onStartup.addListener(initMenu);

// ── Context menu click ─────────────────────────────────────────────────────
chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  const command = (info.selectionText || "").trim();
  const tabId = tab.id;

  if (!command) return;

  if (requiresElevation(command)) {
    await chrome.storage.local.set({ [SUDO_STORAGE_KEY]: { command, tabId } });
    chrome.windows.create({
      url: chrome.runtime.getURL("sudo_prompt.html"),
      type: "popup", width: 420, height: 260, focused: true
    });
    return;
  }

  if (info.menuItemId === ROOT_MENU_ID) {
    // 0 or 1 free terminal
    const target = cachedFreeTerminals.length === 1 ? cachedFreeTerminals[0].id : null;
    await executeCommand(command, tabId, target);

  } else if (info.menuItemId.startsWith("terminal-")) {
    const terminalId = info.menuItemId.replace("terminal-", "");
    await executeCommand(command, tabId, terminalId);
  }
});

// ── Sudo password from popup ───────────────────────────────────────────────
chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.type === "sudo-password-submitted") {
    (async () => {
      const stored = await chrome.storage.local.get(SUDO_STORAGE_KEY);
      const pending = stored[SUDO_STORAGE_KEY];
      if (pending) {
        await chrome.storage.local.remove(SUDO_STORAGE_KEY);
        await executeCommand(pending.command, pending.tabId, null, msg.password);
      }
      sendResponse({ ok: true });
    })();
    return true;
  }
  if (msg.type === "sudo-cancelled") {
    chrome.storage.local.remove(SUDO_STORAGE_KEY);
    sendResponse({ ok: true });
  }
});