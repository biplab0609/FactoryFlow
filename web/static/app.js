const state = { user: null, data: {}, page: "dashboard" };
const content = document.querySelector("#page-content");
const title = document.querySelector("#page-title");
const crumb = document.querySelector("#crumb");
const navigation = document.querySelector("#navigation");
const splashView = document.querySelector("#splash-view");
const loginView = document.querySelector("#login-view");

navigation.innerHTML = [
  ["dashboard", "Dashboard", "dashboard-icon", '<path d="M4 4h7v7H4zM13 4h7v5h-7zM13 11h7v9h-7zM4 13h7v7H4z"/>'],
  ["orders", "Orders", "orders-icon", '<path d="M7 3h10v18H7zM10 7h4M10 11h4M10 15h4"/>'],
  ["clients", "Clients", "clients-icon", '<path d="M8 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM2 21a6 6 0 0 1 12 0M17 9a3 3 0 1 0 0-6M15 14a5 5 0 0 1 7 5"/>'],
  ["production", "Production", "production-icon", '<path d="M12 3v3M12 18v3M3 12h3M18 12h3M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z"/>'],
  ["inventory", "Inventory", "inventory-icon", '<path d="m4 7 8-4 8 4-8 4-8-4ZM4 7v10l8 4 8-4V7M12 11v10"/>'],
  ["tasks", "Tasks", "tasks-icon", '<path d="M9 12l2 2 4-5M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z"/>'],
  ["employees", "Employees", "employees-icon", '<path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4 21a8 8 0 0 1 16 0M16 11h5M18.5 8.5v5"/>'],
  ["quality", "Quality", "quality-icon", '<path d="m12 3 7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6l7-3ZM9 12l2 2 4-5"/>'],
  ["dispatches", "Dispatches", "dispatches-icon", '<path d="M3 7h11v10H3zM14 11h4l3 3v3h-7zM7 20a2 2 0 1 0 0-4 2 2 0 0 0 0 4ZM18 20a2 2 0 1 0 0-4 2 2 0 0 0 0 4Z"/>'],
  ["reports", "Reports", "reports-icon", '<path d="M4 19V5M4 19h16M8 16v-5M12 16V8M16 16v-7"/>'],
].map(([page, label, iconClass, path], index) => `<button data-page="${page}" class="${index === 0 ? "active" : ""}"><span class="nav-icon ${iconClass}"><svg viewBox="0 0 24 24" aria-hidden="true">${path}</svg></span>${label}</button>`).join("");

window.setTimeout(() => {
  splashView.classList.add("hidden");
  loginView.classList.remove("hidden");
}, 1600);

const api = async (path, options = {}) => {
  const response = await fetch(`/api${path}`, { headers: { "Content-Type": "application/json" }, ...options });
  if (!response.ok) throw new Error((await response.json()).detail || "Request failed");
  return response.json();
};
const statusClass = (value) => value.toLowerCase().replaceAll(" ", "-");
const status = (value) => `<span class="status ${statusClass(value)}">${value}</span>`;
const money = (value) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(value);

document.querySelector("#login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = document.querySelector("#login-error"); error.textContent = "";
  const body = { email: document.querySelector("#email").value, password: document.querySelector("#password").value };
  try {
    const result = await api("/auth/login", { method: "POST", body: JSON.stringify(body) });
    state.user = result.user;
    document.querySelector("#user-name").textContent = result.user.name;
    document.querySelector("#user-role").textContent = result.user.role;
    document.querySelector("#avatar").textContent = result.user.name.split(" ").map(part => part[0]).join("").slice(0, 2);
    document.querySelector("#profile-button").textContent = document.querySelector("#avatar").textContent;
    loginView.classList.add("hidden");
    document.querySelector("#app-view").classList.remove("hidden");
    await navigate("dashboard");
  } catch (err) { error.textContent = err.message; }
});

navigation.addEventListener("click", event => {
  const button = event.target.closest("button[data-page]");
  if (button) navigate(button.dataset.page);
});
document.querySelector("#profile-button").addEventListener("click", () => navigate("profile"));

async function navigate(page) {
  state.page = page;
  document.querySelectorAll("#navigation button").forEach(button => button.classList.toggle("active", button.dataset.page === page));
  const labels = {
    dashboard: ["OVERVIEW", "Dashboard"],
    orders: ["OPERATIONS", "Orders"],
    clients: ["RELATIONSHIPS", "Clients"],
    production: ["OPERATIONS", "Production"],
    inventory: ["OPERATIONS", "Inventory"],
    tasks: ["WORKFLOW", "Tasks"],
    employees: ["PEOPLE", "Employees"],
    quality: ["QUALITY", "Quality Checks"],
    dispatches: ["LOGISTICS", "Dispatches"],
    reports: ["INSIGHTS", "Reports"],
    profile: ["ACCOUNT", "Profile"],
  };
  [crumb.textContent, title.textContent] = labels[page];
  content.innerHTML = `<div class="empty">Loading ${title.textContent.toLowerCase()}…</div>`;
  try {
    if (page === "dashboard") renderDashboard(await api("/dashboard"));
    if (page === "orders") renderTable("Orders", await api("/orders"), ["number", "client", "product", "quantity", "due_date", "status", "value"]);
    if (page === "clients") renderTable("Clients", await api("/clients"), ["code", "name", "contact", "phone", "email", "status"]);
    if (page === "tasks") renderTable("Tasks", await api("/tasks"), ["title", "order", "assignee", "due_date", "priority", "status"]);
    if (page === "employees") renderTable("Employees", await api("/employees"), ["employee_id", "name", "designation", "department", "phone", "email", "status"]);
    if (page === "quality") renderTable("Quality Checks", await api("/quality"), ["number", "order", "date", "inspector", "passed", "rejected", "status"]);
    if (page === "dispatches") renderTable("Dispatches", await api("/dispatches"), ["number", "order", "date", "transporter", "tracking", "status"]);
    if (page === "inventory") renderInventory(await api("/inventory"));
    if (page === "production") renderProduction(await api("/dashboard"));
    if (page === "reports") renderReports();
    if (page === "profile") renderProfile();
  } catch (err) { content.innerHTML = `<div class="empty">Unable to load data: ${err.message}</div>`; }
}

function renderDashboard(data) {
  content.innerHTML = `<section class="metrics">
    ${metric("Active orders", data.active_orders, "blue")}${metric("In production", data.in_production, "blue")}${metric("Completed", data.completed, "green")}${metric("Delayed", data.delayed, "red")}
  </section><section class="sections"><div class="panel"><h2>Recent orders</h2><table class="data-table"><thead><tr><th>Order</th><th>Client</th><th>Quantity</th><th>Status</th></tr></thead><tbody>${data.recent_orders.map(order => `<tr><td><b>${order.number}</b></td><td>${order.client}</td><td>${order.quantity} units</td><td>${status(order.status)}</td></tr>`).join("")}</tbody></table></div>
  <div class="panel"><h2>Quick actions</h2><div class="quick-actions"><button onclick="navigate('orders')">${actionIcon('orders')}<span>Orders</span><span class="action-arrow">→</span></button><button onclick="navigate('production')">${actionIcon('production')}<span>Production</span><span class="action-arrow">→</span></button><button onclick="navigate('inventory')">${actionIcon('inventory')}<span>Inventory</span><span class="action-arrow">→</span></button><button onclick="navigate('tasks')">${actionIcon('tasks')}<span>Tasks</span><span class="action-arrow">→</span></button></div></div></section>`;
}
const metric = (label, count, tone) => `<article class="metric ${tone}"><p>${label}</p><strong>${count}</strong></article>`;
const actionIcon = (name) => {
  const icons = {
    orders: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h10v18H7zM10 3v4h4V3M10 12h4M10 16h4"/></svg>',
    production: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z"/></svg>',
    inventory: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m4 7 8-4 8 4-8 4-8-4ZM4 7v10l8 4 8-4V7M12 11v10"/></svg>',
    tasks: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 12l2 2 4-5M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z"/></svg>',
  };
  return `<span class="action-icon">${icons[name]}</span>`;
};

function renderTable(name, rows, fields) {
  const prettify = field => field.replaceAll("_", " ").replace(/\b\w/g, char => char.toUpperCase());
  const cell = (row, field) => field === "status" ? status(row[field]) : field === "value" ? money(row[field]) : row[field] || "—";
  content.innerHTML = `<section class="table-card"><div class="toolbar"><h2>${name} <small class="muted">(${rows.length})</small></h2><input class="search" placeholder="Search ${name.toLowerCase()}" aria-label="Search ${name}"></div><table class="data-table"><thead><tr>${fields.map(field => `<th>${prettify(field)}</th>`).join("")}</tr></thead><tbody>${rows.map(row => `<tr>${fields.map(field => `<td>${cell(row, field)}</td>`).join("")}</tr>`).join("")}</tbody></table></section>`;
  content.querySelector(".search").addEventListener("input", event => {
    const term = event.target.value.toLowerCase();
    content.querySelectorAll("tbody tr").forEach((row, index) => row.hidden = !JSON.stringify(rows[index]).toLowerCase().includes(term));
  });
}

function renderInventory(data) {
  content.innerHTML = `<section class="stock-grid"><article class="stock-card"><p>Raw materials</p><strong>${data.raw_materials}</strong><small>Items in stock</small></article><article class="stock-card"><p>Finished goods</p><strong>${data.finished_goods}</strong><small>Items ready for dispatch</small></article><article class="stock-card"><p>Low stock alerts</p><strong style="color:var(--red)">${data.low_stock_alerts}</strong><small>Items need attention</small></article></section><section class="panel" style="margin-top:20px"><h2>Stock summary</h2><table class="data-table"><tbody><tr><td>Total items</td><td><b>${data.total_items}</b></td></tr><tr><td>Total stock value</td><td><b>${data.total_value}</b></td></tr><tr><td>Stock in today</td><td><b style="color:var(--green)">+${data.stock_in_today} items</b></td></tr><tr><td>Stock out today</td><td><b style="color:var(--red)">-${data.stock_out_today} items</b></td></tr></tbody></table></section>`;
}
function renderProduction(data) {
  content.innerHTML = `<section class="metrics">${metric("Today's production", data.daily_production, "blue")}${metric("Active orders", data.active_orders, "blue")}${metric("Completed", data.completed, "green")}${metric("Delayed", data.delayed, "red")}</section>
  <section class="production-grid">
    <article class="chart-card trend-card">
      <div><h2>Shift output trend</h2><p class="muted">Units produced across the week</p></div>
      <svg class="line-chart" viewBox="0 0 420 190" role="img" aria-label="Production trend from Monday to Friday">
        <path class="chart-grid" d="M30 40H390M30 85H390M30 130H390M30 175H390"/>
        <path class="chart-fill" d="M30 150 L120 100 L210 119 L300 67 L390 40 L390 175 L30 175 Z"/>
        <path class="chart-line" d="M30 150 L120 100 L210 119 L300 67 L390 40"/>
        <g class="chart-dots"><circle cx="30" cy="150" r="5"/><circle cx="120" cy="100" r="5"/><circle cx="210" cy="119" r="5"/><circle cx="300" cy="67" r="5"/><circle cx="390" cy="40" r="5"/></g>
      </svg>
      <div class="chart-axis"><span>Mon</span><span>Tue</span><span>Wed</span><span>Thu</span><span>Fri</span></div>
    </article>
    <article class="chart-card">
      <div><h2>Work center output</h2><p class="muted">Units by center</p></div>
      <div class="bar-chart">
        <div><span style="height:100%;background:var(--blue)"></span><b>650</b><small>A</small></div>
        <div><span style="height:62%;background:var(--green)"></span><b>400</b><small>B</small></div>
        <div><span style="height:31%;background:var(--orange)"></span><b>200</b><small>C</small></div>
      </div>
    </article>
    <article class="chart-card quality-card">
      <div><h2>Quality split</h2><p class="muted">Latest inspected batch</p></div>
      <div class="donut-wrap"><div class="donut-chart"></div><div class="donut-center"><b>218</b><span>Total</span></div></div>
      <div class="chart-legend"><span><i style="background:var(--green)"></i>Passed 190</span><span><i style="background:var(--red)"></i>Rejected 10</span><span><i style="background:var(--orange)"></i>Rework 18</span></div>
    </article>
  </section>`;
}

function renderReports() {
  const reports = [
    ["Sales Reports", "Orders", "orders"],
    ["Production Reports", "Production", "production"],
    ["Inventory Reports", "Inventory", "inventory"],
    ["Employee Reports", "Employees", "employees"],
    ["Quality Reports", "Quality Checks", "quality"],
    ["Dispatch Reports", "Dispatches", "dispatches"],
  ];
  content.innerHTML = `<section class="report-grid">${reports.map(([name, label, page]) => `<button onclick="navigate('${page}')" class="report-card"><b>${name}</b><span>${label}</span></button>`).join("")}</section>`;
}

function renderProfile() {
  const user = state.user || { name: "John Doe", role: "Production Manager", email: "manager@factoryflow.com" };
  const initials = user.name.split(" ").map(part => part[0]).join("").slice(0, 2);
  content.innerHTML = `<section class="profile-panel"><div class="profile-avatar">${initials}</div><h2>${user.name}</h2><p class="muted">${user.role}</p><table class="data-table"><tbody><tr><td>Email</td><td><b>${user.email}</b></td></tr><tr><td>Language</td><td><b>English</b></td></tr><tr><td>Workspace</td><td><b>FactoryFlow Demo</b></td></tr><tr><td>Version</td><td><b>1.0.0</b></td></tr></tbody></table></section>`;
}
