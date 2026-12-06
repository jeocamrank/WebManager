const button = document.getElementById("add");
const status = document.getElementById("status");

button.addEventListener("click", async () => {
  button.disabled = true;
  status.textContent = "Đang kết nối…";
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab || tab.incognito) throw new Error("Hãy chọn một tab thường trong trình duyệt.");
    const { profile } = await chrome.runtime.sendMessage({ type: "get_profile" });
    const port = chrome.runtime.connectNative("com.webmanager.bridge");
    let received = false;
    port.onMessage.addListener((reply) => {
      received = true;
      status.textContent = reply.ok ? "Đã thêm tab vào WebManager." : reply.error;
      button.disabled = false;
      port.disconnect();
    });
    port.onDisconnect.addListener(() => {
      void chrome.runtime.lastError;
      if (!received) status.textContent = "Hãy mở WebManager và kết nối native host rồi thử lại.";
      button.disabled = false;
    });
    port.postMessage({ type: "add", profile, tab: { tabId: tab.id, windowId: tab.windowId, title: (tab.title || "").slice(0, 512), audible: Boolean(tab.audible) } });
  } catch (error) {
    status.textContent = error.message;
    button.disabled = false;
  }
});
