const form = document.getElementById("shorten-form");
const urlInput = document.getElementById("url");
const titleInput = document.getElementById("title");
const aliasInput = document.getElementById("custom-code");
const expiryInput = document.getElementById("expiry-days");
const submitButton = document.getElementById("submit-button");
const message = document.getElementById("message");
const result = document.getElementById("result");
const shortUrl = document.getElementById("short-url");
const originalUrl = document.getElementById("original-url");
const copyButton = document.getElementById("copy-button");
const qrLink = document.getElementById("qr-link");
const linksBody = document.getElementById("links-body");
const searchInput = document.getElementById("search");

document.getElementById("base-preview").textContent = `${window.location.host}/`;

function detectWebsiteName(url) {
  try {
    const hostname = new URL(url).hostname
      .replace(/^www\./, "");

    const parts = hostname.split(".");
    const name = parts.length > 1
      ? parts[parts.length - 2]
      : parts[0];

    return name.charAt(0).toUpperCase() + name.slice(1);
  } catch {
    return "";
  }
}

// Update website name when URL is entered
urlInput.addEventListener("input", () => {
  titleInput.value = detectWebsiteName(urlInput.value.trim());
});
function showMessage(text, isError = true) {
  message.textContent = text;
  message.className = isError ? "message error" : "message success-message";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  message.textContent = "";
  result.hidden = true;
  submitButton.disabled = true;
  submitButton.innerHTML = "Creating…";
  try {
    const response = await fetch("/api/shorten", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        url: urlInput.value.trim(),
        title: titleInput.value.trim(),
        custom_code: aliasInput.value.trim(),
        expiry_days: expiryInput.value
      })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Unable to create this link.");
    shortUrl.href = data.short_url;
    shortUrl.textContent = data.short_url;
    originalUrl.textContent = `Destination: ${data.original_url}`;
    qrLink.href = `/api/qr/${encodeURIComponent(data.short_code)}`;
    result.hidden = false;
    showMessage(data.message, false);
    await loadLinks();
  } catch (error) {
    showMessage(error.message || "Something went wrong.");
  } finally {
    submitButton.disabled = false;
    submitButton.innerHTML = 'Create short link <span>→</span>';
  }
});

copyButton.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(shortUrl.href);
    copyButton.textContent = "Copied ✓";
    setTimeout(() => { copyButton.textContent = "Copy link"; }, 1600);
  } catch {
    showMessage("Copy failed. Select and copy the short link manually.");
  }
});

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
  })[char]);
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value.replace(" ", "T") + (value.endsWith("Z") ? "" : "Z"));
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString();
}

async function loadLinks() {
  try {
    const response = await fetch(`/api/urls?q=${encodeURIComponent(searchInput.value.trim())}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not load links.");
    document.getElementById("total-links").textContent = data.stats.total_links;
    document.getElementById("total-clicks").textContent = data.stats.total_clicks;
    document.getElementById("active-links").textContent = data.stats.active_links;
    if (!data.urls.length) {
      linksBody.innerHTML = '<tr><td colspan="5" class="empty">No links found. Create your first short link above.</td></tr>';
      return;
    }
    linksBody.innerHTML = data.urls.map((item) => `
      <tr>
        <td class="link-cell">
          <strong>${escapeHtml(item.title || item.short_code)}</strong>
          <a href="${escapeHtml(item.short_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.short_url)}</a>
          <small class="destination">${escapeHtml(item.original_url)}</small>
        </td>
        <td class="click-cell">${item.clicks}</td>
        <td>${escapeHtml(formatDate(item.created_at))}</td>
        <td><span class="status ${item.expired ? "expired" : "active"}">${item.expired ? "Expired" : "Active"}</span></td>
        <td class="actions">
          <a title="Open QR code" href="/api/qr/${encodeURIComponent(item.short_code)}" target="_blank" rel="noopener noreferrer">QR</a>
          <button class="delete-button" data-code="${escapeHtml(item.short_code)}" type="button" title="Delete link">Delete</button>
        </td>
      </tr>`).join("");
  } catch (error) {
    linksBody.innerHTML = `<tr><td colspan="5" class="empty">${escapeHtml(error.message)}</td></tr>`;
  }
}

linksBody.addEventListener("click", async (event) => {
  const button = event.target.closest(".delete-button");
  if (!button) return;
  const code = button.dataset.code;
  if (!window.confirm(`Delete the short link "${code}"? This cannot be undone.`)) return;
  try {
    const response = await fetch(`/api/urls/${encodeURIComponent(code)}`, { method: "DELETE" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Delete failed.");
    if (shortUrl.textContent.endsWith(`/${code}`)) result.hidden = true;
    showMessage(data.message, false);
    await loadLinks();
  } catch (error) {
    showMessage(error.message);
  }
});

document.getElementById("refresh-button").addEventListener("click", loadLinks);
let searchTimer;
searchInput.addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(loadLinks, 250);
});
loadLinks();
