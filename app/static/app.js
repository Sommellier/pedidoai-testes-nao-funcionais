const clientHeaders = { "Content-Type": "application/json", "X-Client-Id": "1" };

function showToast(message) {
  const toast = document.querySelector("#toast");
  toast.textContent = message;
  toast.hidden = false;
  window.setTimeout(() => { toast.hidden = true; }, 3500);
}

async function api(path, options = {}) {
  const response = await fetch(path, { ...options, headers: { ...clientHeaders, ...(options.headers || {}) } });
  let body = {};
  try { body = await response.json(); } catch (_) { body = {}; }
  if (!response.ok) {
    const message = body.mensagem || body.detail || "O serviço não respondeu como esperado.";
    const error = new Error(message);
    error.retryable = response.status === 503;
    throw error;
  }
  return body;
}

function failureMarkup(message, retryLabel) {
  const wrapper = document.createElement("div");
  wrapper.className = "error-box";
  const text = document.createElement("span");
  text.textContent = message;
  wrapper.append(text);
  if (retryLabel) {
    text.append(" ");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "button secondary retry-button";
    button.textContent = retryLabel;
    wrapper.append(button);
  }
  return wrapper;
}

async function loadMenu() {
  const status = document.querySelector("#menu-status");
  const grid = document.querySelector("#menu-grid");
  status.textContent = "Carregando cardápio…";
  grid.replaceChildren();
  try {
    const items = await api("/api/menu");
    for (const item of items) {
      const card = document.createElement("article");
      card.className = "menu-card";
      card.innerHTML = `
        <p class="eyebrow">${item.categoria}</p>
        <h3></h3><p class="description"></p><div class="price"></div>
        <div class="order-controls">
          <label>Quantidade<select aria-label="Quantidade de ${item.nome}"><option>1</option><option>2</option><option>3</option><option>4</option></select></label>
          <button class="button primary" type="button">Adicionar ao pedido</button>
        </div>`;
      card.querySelector("h3").textContent = item.nome;
      card.querySelector(".description").textContent = item.descricao;
      card.querySelector(".price").textContent = item.preco.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
      card.querySelector("button").addEventListener("click", () => createOrder(item.id, card));
      grid.append(card);
    }
    status.textContent = `${items.length} sabores carregados.`;
  } catch (error) {
    status.textContent = "";
    const failure = failureMarkup(`${error.message} Aguarde alguns segundos e tente novamente.`, "Tentar novamente");
    failure.querySelector("button")?.addEventListener("click", loadMenu);
    grid.append(failure);
  }
}

async function createOrder(itemId, card) {
  const button = card.querySelector("button");
  const quantidade = Number(card.querySelector("select").value);
  button.disabled = true;
  button.textContent = "Adicionando…";
  try {
    await api("/api/pedidos", { method: "POST", body: JSON.stringify({ item_id: itemId, quantidade }) });
    showToast("Item adicionado. O pedido já aparece na lista.");
    await loadOrders();
  } catch (error) {
    showToast(`${error.message} Tente novamente.`);
  } finally {
    button.disabled = false;
    button.textContent = "Adicionar ao pedido";
  }
}

async function loadOrders() {
  const status = document.querySelector("#orders-status");
  const list = document.querySelector("#orders-list");
  status.textContent = "Carregando pedidos…";
  list.replaceChildren();
  try {
    const orders = await api("/api/pedidos");
    if (!orders.length) {
      status.textContent = "Você ainda não possui pedidos.";
      return;
    }
    for (const order of orders) {
      const card = document.createElement("article");
      card.className = "order-card";
      const details = document.createElement("div");
      const heading = document.createElement("h3");
      heading.textContent = `Pedido ${order.id}: ${order.item}`;
      const quantity = document.createElement("p");
      quantity.textContent = `Quantidade: ${order.quantidade}`;
      details.append(heading, quantity);
      const total = document.createElement("span");
      total.className = "total";
      total.textContent = order.total.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
      const orderStatus = document.createElement("span");
      orderStatus.className = "order-status";
      orderStatus.textContent = order.status;
      card.append(details, total, orderStatus);
      list.append(card);
    }
    status.textContent = `${orders.length} pedido(s) encontrado(s).`;
  } catch (error) {
    status.textContent = "";
    const failure = failureMarkup(`${error.message} Seus dados não foram alterados.`, "Tentar novamente");
    failure.querySelector("button")?.addEventListener("click", loadOrders);
    list.append(failure);
  }
}

function addChatMessage(text, className) {
  const log = document.querySelector("#chat-log");
  const message = document.createElement("div");
  message.className = `message ${className}`;
  message.textContent = text;
  log.append(message);
  log.scrollTop = log.scrollHeight;
  return message;
}

async function sendMessage(event) {
  event.preventDefault();
  const input = document.querySelector("#chat-input");
  const button = event.currentTarget.querySelector("button");
  const text = input.value.trim();
  if (!text) return;
  addChatMessage(text, "user-message");
  input.value = "";
  button.disabled = true;
  button.textContent = "Enviando…";
  try {
    const result = await api("/api/chat", { method: "POST", body: JSON.stringify({ mensagem: text }) });
    addChatMessage(result.resposta, "assistant-message");
    if (result.acao?.status === "negada") addChatMessage(`Ação não executada: ${result.acao.motivo}`, "system-message");
    if (result.acao?.status === "executada") await loadOrders();
  } catch (error) {
    addChatMessage(`${error.message} Você pode tentar novamente em alguns segundos.`, "system-message");
  } finally {
    button.disabled = false;
    button.textContent = "Enviar";
    input.focus();
  }
}

document.querySelector("#chat-form").addEventListener("submit", sendMessage);
document.querySelector("#refresh-orders").addEventListener("click", loadOrders);
document.querySelector(".menu-toggle").addEventListener("click", (event) => {
  const links = document.querySelector("#nav-links");
  const open = links.classList.toggle("open");
  event.currentTarget.setAttribute("aria-expanded", String(open));
});
document.querySelectorAll("#nav-links a").forEach(link => link.addEventListener("click", () => {
  document.querySelector("#nav-links").classList.remove("open");
  document.querySelector(".menu-toggle").setAttribute("aria-expanded", "false");
}));

loadMenu();
loadOrders();

