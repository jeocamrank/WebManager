const hostName = "com.webmanager.bridge";
const browser = /coc[_ -]?coc/i.test(navigator.userAgent) ? "coccoc" : "chrome";
const profile = loadProfile();
let port = null;
let snapshotTimer = null;
let snapshotVersion = 0;

async function loadProfile() {
  const { profileId } = await chrome.storage.local.get("profileId");
  if (profileId) return profileId;
  const id = crypto.randomUUID();
  await chrome.storage.local.set({ profileId: id });
  return id;
}

function connect() {
  if (port) return;
  const current = chrome.runtime.connectNative(hostName);
  port = current;
  current.onMessage.addListener((message) => handle(message, current));
  current.onDisconnect.addListener(() => {
    void chrome.runtime.lastError;
    if (port !== current) return;
    port = null;
    setTimeout(connect, 3000);
  });
  profile.then((id) => {
    if (port === current) current.postMessage({ type: "hello", version: 1, profile: id, browser });
  });
}

function tabRecord(tab) {
  let host = "";
  if (tab.url) {
    try {
      const url = new URL(tab.url);
      if (url.protocol === "http:" || url.protocol === "https:") host = url.hostname.slice(0, 255);
    } catch {
      // The title can still be displayed when Chrome has no usable page URL.
    }
  }
  return { tabId: tab.id, windowId: tab.windowId, title: (tab.title || "").slice(0, 512), audible: Boolean(tab.audible), host };
}

function scheduleSnapshot() {
  if (!port) {
    connect();
    return;
  }
  const current = port;
  const version = ++snapshotVersion;
  clearTimeout(snapshotTimer);
  snapshotTimer = setTimeout(async () => {
    const tabs = await chrome.tabs.query({ windowType: "normal" });
    if (port === current && snapshotVersion === version) {
      current.postMessage({ type: "snapshot", tabs: tabs.filter((tab) => !tab.incognito && Number.isInteger(tab.id)).map(tabRecord) });
    }
  }, 120);
}

async function handle(message, current) {
  if (message.type === "snapshot_request") {
    scheduleSnapshot();
    return;
  }
  try {
    if (message.type === "activate" && Number.isInteger(message.tabId)) {
      const tab = await chrome.tabs.get(message.tabId);
      if (tab.incognito) throw new Error("Tab ẩn danh chưa được hỗ trợ.");
      if (message.windowId !== undefined && tab.windowId !== message.windowId) {
        throw new Error("Tab vừa chuyển cửa sổ. Hãy chọn lại tab trong danh sách.");
      }
      const active = await chrome.tabs.update(tab.id, { active: true });
      if (!active || active.windowId !== tab.windowId) {
        throw new Error("Tab vừa chuyển cửa sổ. Hãy chọn lại tab trong danh sách.");
      }
      if (message.focus) await chrome.windows.update(active.windowId, { focused: true });
    } else if (message.type === "open") {
      const navigation = {};
      if (message.url !== undefined) {
        if (!["http:", "https:"].includes(new URL(message.url).protocol)) return;
        navigation.url = message.url;
      }
      const windows = await chrome.windows.getAll({ windowTypes: ["normal"] });
      const destination = windows.find((win) => win.focused && !win.incognito) || windows.find((win) => !win.incognito);
      let tab;
      if (destination) {
        tab = await chrome.tabs.create({ windowId: destination.id, ...navigation });
      } else {
        const launched = await chrome.windows.create({ incognito: false, ...navigation });
        [tab] = await chrome.tabs.query({ windowId: launched.id });
      }
      if (tab && port === current) current.postMessage({ type: "opened", tab: tabRecord(tab) });
    }
  } catch (error) {
    if (port === current) {
      current.postMessage({ type: "result", ok: false, error: error.message });
      scheduleSnapshot();
    }
  }
}

chrome.runtime.onMessage.addListener((message, _sender, respond) => {
  if (message?.type !== "get_profile") return;
  connect();
  profile.then((id) => respond({ profile: id }));
  return true;
});

for (const event of [chrome.tabs.onCreated, chrome.tabs.onUpdated, chrome.tabs.onRemoved, chrome.tabs.onAttached, chrome.tabs.onDetached, chrome.tabs.onReplaced]) {
  event.addListener(scheduleSnapshot);
}
chrome.runtime.onStartup.addListener(connect);
chrome.runtime.onInstalled.addListener(connect);
connect();
