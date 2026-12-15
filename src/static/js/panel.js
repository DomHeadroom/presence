function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie != "") {
    const cookies = document.cookie.split(";");
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      // Does this cookie string begin with the name we want?
      if (cookie.substring(0, name.length + 1) == name + "=") {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}
const csrftoken = getCookie("csrftoken");

async function fetchWithCsrf(url, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("X-CSRFToken", csrftoken);
  options.headers = headers;

  const response = await fetch(url, options);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response;
}

const strings = {
  open: "aperta",
  closed: "chiusa",
  ring: "suona",
  unavailable: "non disponibile",
  error: "errore",
};

const rtf = new Intl.RelativeTimeFormat("it", { numeric: "auto" });
const UNITS = [
  ["year", 31536000],
  ["month", 2592000],
  ["day", 86400],
  ["hour", 3600],
  ["minute", 60],
  ["second", 1],
];

function timeAgo(dateAttr) {
  const seconds = (new Date(dateAttr) - Date.now()) / 1000;
  if (isNaN(seconds)) return "";
  for (const [unit, size] of UNITS) {
    if (Math.abs(seconds) >= size || unit === "second") {
      return rtf.format(Math.trunc(seconds / size), unit);
    }
  }
}

function setError(label_id) {
  const label = document.querySelector(label_id);
  label.classList.remove("label-default", "label-warning", "label-success");
  label.classList.add("label-danger");
  label.innerText = strings.error;
}

async function openExternal() {
  try {
    const header = await fetchWithCsrf("/gates/external/open/", { method: "POST" });
    const body = await header.json();
    if (body) waitRing(body);
  } catch (e) {
    setError("#external-status");
  }
}

async function openInternal() {
  document.getElementById("internal-button").disabled = true;
  try {
    await fetchWithCsrf("/gates/internal/open/", { method: "POST" });
  } catch (e) {
    setError("#internal-status");
    document.getElementById("internal-button").disabled = false;
  }
}

function updateLabel(label_id, state) {
  const label = document.querySelector(label_id);
  label.classList.remove(
    "label-default",
    "label-warning",
    "label-success",
    "label-danger",
  );
  label.innerText = strings[state.description];

  if (state.id == 0) label.classList.add("label-default");
  else if (state.id == 1) label.classList.add("label-success");
  else if (state.id == 2) label.classList.add("label-warning");
  else label.classList.add("label-default");
}

function waitRing(response) {
  document.querySelector("#external-button").disabled = true;
  const endpoint = "/gates/external/" + "?req_id=" + response.req_id;
  const interval = setInterval(async function () {
    try {
      const header = await fetchWithCsrf(endpoint);
      const response = await header.json();
      updateLabel("#external-status", response);
      if (response.id !== 2) {
        clearInterval(interval);
        document.querySelector("#external-button").disabled = response.id === 3;
      }
    } catch (e) {
      setError("#external-status");
      document.querySelector("#external-button").disabled = true;
    }
  }, 1000);
}

async function update() {
  try {
    const headerGates = await fetch("/gates/");
    const bodyGates = await headerGates.json();
    for (const gate of bodyGates) {
      const [name, state] = Object.entries(gate)[0];
      const labelId = name === "internal" ? "#internal-status" : "#external-status";
      updateLabel(labelId, state);
      if (name === "internal") {
        const button = document.getElementById("internal-button");
        const allowed = button.dataset.allowed === "true";
        button.disabled = !allowed || state.id === 1;
      } else if (name === "external" && state.id !== 2) {
        document.getElementById("external-button").disabled = state.id === 3;
      }
    }
  } catch (e) {
    console.error(e);
    setError("#internal-status");
    setError("#external-status");
  }

  try {
    const headerReqInternal = await fetch("/requests/internal/?limit=5");
    const bodyReqInternal = await headerReqInternal.json();
    document.querySelector("#requests").innerHTML = bodyReqInternal
      .map((resp) => {
        const user = `<div class="user">${resp.user}</div>`;
        const date = `<div class="timeago" >${timeAgo(resp.time)}</div>`;
        const entry = `<div class="entry">${user}${date}</div>`;
        return entry;
      })
      .join("");
  } catch (e) {
    console.error(e);
  }
}

window.addEventListener("load", () => {
  update();
  setInterval(update, 5000);
  document.querySelector(".navbar-toggle").onclick = () => {
    document.querySelector("#navbar").classList.toggle("collapse");
  };
});
