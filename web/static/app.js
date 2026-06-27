const state = { token: null, user: null, data: {}, page: "dashboard" };
const content = document.querySelector("#page-content");
const title = document.querySelector("#page-title");
const crumb = document.querySelector("#crumb");
const navigation = document.querySelector("#navigation");
const splashView = document.querySelector("#splash-view");
const loginView = document.querySelector("#login-view");

const navItems = [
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
];

const permissionFor = (page) => page === "stock-details" ? "inventory" : page;
const canAccess = (page) => !state.user || (Array.isArray(state.user.permissions) && state.user.permissions.includes(permissionFor(page)));
const canWrite = () => state.user && state.user.role !== "client";
const renderNavigation = () => {
  const allowedItems = navItems.filter(([page]) => canAccess(page));
  navigation.innerHTML = allowedItems.map(([page, label, iconClass, path]) => `<button data-page="${page}" class="${state.page === page ? "active" : ""}"><span class="nav-icon ${iconClass}"><svg viewBox="0 0 24 24" aria-hidden="true">${path}</svg></span>${label}</button>`).join("");
};
renderNavigation();

window.setTimeout(() => {
  splashView.classList.add("hidden");
  loginView.classList.remove("hidden");
}, 1600);

const api = async (path, options = {}) => {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (state.token) headers.Authorization = `Bearer ${state.token}`;
  const response = await fetch(`/api${path}`, { ...options, headers });
  if (!response.ok) throw new Error((await response.json()).detail || "Request failed");
  return response.json();
};
const statusClass = (value) => String(value).toLowerCase().replaceAll(" ", "-");
const status = (value) => `<span class="status ${statusClass(value)}">${value}</span>`;
const money = (value) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(value);
const pretty = (field) => field.replaceAll("_", " ").replace(/\b\w/g, char => char.toUpperCase());
const valueOrDash = (value) => value === undefined || value === null || value === "" ? "-" : value;

const formValues = (form) => {
  const values = {};
  for (const [key, value] of new FormData(form).entries()) {
    if (value !== "") values[key] = value;
  }
  return values;
};
const showFeedback = (message, tone = "success") => {
  const box = content.querySelector(".form-feedback");
  if (box) {
    box.textContent = message;
    box.dataset.tone = tone;
  }
};
const submitJson = async (form, path, method, body) => {
  const button = form.querySelector("button[type='submit']");
  button.disabled = true;
  try {
    await api(path, { method, body: JSON.stringify(body) });
    showFeedback("Saved successfully.");
    await navigate(state.page);
  } catch (err) {
    showFeedback(err.message, "error");
  } finally {
    button.disabled = false;
  }
};

document.querySelector("#login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = document.querySelector("#login-error"); error.textContent = "";
  const body = { email: document.querySelector("#email").value, password: document.querySelector("#password").value };
  try {
    const result = await api("/auth/login", { method: "POST", body: JSON.stringify(body) });
    state.token = result.access_token;
    state.user = result.user;
    document.querySelector("#user-name").textContent = result.user.name;
    document.querySelector("#user-role").textContent = result.user.title;
    document.querySelector("#avatar").textContent = result.user.name.split(" ").map(part => part[0]).join("").slice(0, 2);
    document.querySelector("#profile-button").textContent = document.querySelector("#avatar").textContent;
    renderNavigation();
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
  if (!canAccess(page)) {
    content.innerHTML = `<div class="empty">You do not have permission to access this screen.</div>`;
    return;
  }
  state.page = page;
  renderNavigation();
  const labels = {
    dashboard: ["OVERVIEW", "Dashboard"],
    orders: ["OPERATIONS", "Orders"],
    clients: ["RELATIONSHIPS", "Clients"],
    production: ["OPERATIONS", "Production"],
    inventory: ["OPERATIONS", "Inventory"],
    "stock-details": ["OPERATIONS", "Stock Details"],
    tasks: ["WORKFLOW", "Tasks"],
    employees: ["PEOPLE", "Employees"],
    quality: ["QUALITY", "Quality Checks"],
    dispatches: ["LOGISTICS", "Dispatches"],
    reports: ["INSIGHTS", "Reports"],
    profile: ["ACCOUNT", "Profile"],
  };
  [crumb.textContent, title.textContent] = labels[page];
  content.innerHTML = `<div class="empty">Loading ${title.textContent.toLowerCase()}...</div>`;
  try {
    if (page === "dashboard") renderDashboard(await api("/dashboard"));
    if (page === "orders") renderOrders(await api("/orders"));
    if (page === "clients") renderClients(await api("/clients"));
    if (page === "tasks") renderTasks(await api("/tasks"));
    if (page === "employees") renderEmployees(await api("/employees"));
    if (page === "quality") renderTable("Quality Checks", await api("/quality"), ["number", "order", "date", "inspector", "passed", "rejected", "status"]);
    if (page === "dispatches") renderTable("Dispatches", await api("/dispatches"), ["number", "order", "date", "transporter", "tracking", "status"]);
    if (page === "inventory") renderInventory(await api("/inventory"));
    if (page === "stock-details") renderStockDetails();
    if (page === "production") renderProduction(await api("/dashboard"));
    if (page === "reports") renderReports();
    if (page === "profile") renderProfile();
  } catch (err) { content.innerHTML = `<div class="empty">Unable to load data: ${err.message}</div>`; }
}

function renderDashboard(data) {
  const actions = [
    ["orders", "Orders"],
    ["production", "Production"],
    ["inventory", "Inventory"],
    ["tasks", "Tasks"],
  ].filter(([page]) => canAccess(page));
  content.innerHTML = `<section class="metrics">
    ${metric("Active orders", data.active_orders, "blue")}${metric("In production", data.in_production, "blue")}${metric("Completed", data.completed, "green")}${metric("Delayed", data.delayed, "red")}
  </section><section class="sections"><div class="panel"><h2>Recent orders</h2><table class="data-table"><thead><tr><th>Order</th><th>Client</th><th>Quantity</th><th>Status</th></tr></thead><tbody>${data.recent_orders.map(order => `<tr><td><b>${order.number}</b></td><td>${order.client}</td><td>${order.quantity} units</td><td>${status(order.status)}</td></tr>`).join("")}</tbody></table></div>
  <div class="panel"><h2>Quick actions</h2><div class="quick-actions">${actions.map(([page, label]) => `<button onclick="navigate('${page}')">${actionIcon(page)}<span>${label}</span><span class="action-arrow">&gt;</span></button>`).join("")}</div></div></section>`;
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

function renderTable(name, rows, fields, controls = "") {
  const cell = (row, field) => field === "status" ? status(row[field]) : field === "value" ? money(row[field]) : valueOrDash(row[field]);
  content.innerHTML = `<section class="table-card"><div class="toolbar"><h2>${name} <small class="muted">(${rows.length})</small></h2><input class="search" placeholder="Search ${name.toLowerCase()}" aria-label="Search ${name}"></div>${controls}<div class="table-scroll"><table class="data-table"><thead><tr>${fields.map(field => `<th>${pretty(field)}</th>`).join("")}</tr></thead><tbody>${rows.map(row => `<tr>${fields.map(field => `<td>${cell(row, field)}</td>`).join("")}</tr>`).join("")}</tbody></table></div></section>`;
  content.querySelector(".search").addEventListener("input", event => {
    const term = event.target.value.toLowerCase();
    content.querySelectorAll("tbody tr").forEach((row, index) => row.hidden = !JSON.stringify(rows[index]).toLowerCase().includes(term));
  });
}

function formPanel(titleText, formId, fields, buttonLabel) {
  return `<div class="form-panel"><div><h3>${titleText}</h3><p class="muted">Complete the fields and save the record.</p></div><form id="${formId}" class="inline-form"><div class="form-grid">${fields.join("")}</div><button class="primary small" type="submit">${buttonLabel}</button></form><p class="form-feedback" aria-live="polite"></p></div>`;
}
const input = (name, label, type = "text", attrs = "") => `<label>${label}<input name="${name}" type="${type}" ${attrs}></label>`;
const select = (name, label, options, attrs = "") => `<label>${label}<select name="${name}" ${attrs}>${options.map(option => `<option value="${option}">${option}</option>`).join("")}</select></label>`;
const optionalSelect = (name, label, options) => `<label>${label}<select name="${name}"><option value="">No change</option>${options.map(option => `<option value="${option}">${option}</option>`).join("")}</select></label>`;

function renderClients(rows) {
  const controls = canWrite() ? formPanel("Client onboarding", "client-form", [
    input("name", "Company", "text", "required"),
    input("contact", "Contact person", "text", "required"),
    input("phone", "Phone", "tel", "required"),
    input("email", "Email", "email", "required"),
    input("gst", "GST"),
    input("address", "Address"),
  ], "Add client") : "";
  renderTable("Clients", rows, ["code", "name", "contact", "phone", "email", "status"], controls);
  const form = content.querySelector("#client-form");
  if (form) form.addEventListener("submit", event => {
    event.preventDefault();
    submitJson(form, "/clients", "POST", formValues(form));
  });
}

function renderEmployees(rows) {
  const controls = canWrite() ? formPanel("Employee onboarding", "employee-form", [
    input("name", "Name", "text", "required"),
    input("designation", "Designation", "text", "required"),
    input("department", "Department", "text", "required"),
    input("phone", "Phone", "tel", "required"),
    input("email", "Email", "email", "required"),
    input("joined", "Joined date", "date", "required"),
  ], "Add employee") : "";
  renderTable("Employees", rows, ["employee_id", "name", "designation", "department", "phone", "email", "status"], controls);
  const form = content.querySelector("#employee-form");
  if (form) form.addEventListener("submit", event => {
    event.preventDefault();
    submitJson(form, "/employees", "POST", formValues(form));
  });
}

function renderOrders(rows) {
  const controls = canWrite() ? `<div class="form-split">
    ${formPanel("Add order", "order-add-form", [
      input("client", "Client", "text", "required"),
      input("product", "Product", "text", "required"),
      input("quantity", "Quantity", "number", "required min='1'"),
      input("due_date", "Due date", "date", "required"),
      select("status", "Status", ["Pending", "In Production", "Completed", "Ready for Dispatch"]),
      input("value", "Value", "number", "required min='0'"),
    ], "Add order")}
    ${formPanel("Edit order", "order-edit-form", [
      input("number", "Order number", "text", "required placeholder='ORD-000123'"),
      optionalSelect("status", "Status", ["Pending", "In Production", "Completed", "Ready for Dispatch", "Delivered"]),
      input("due_date", "Due date", "date"),
      input("quantity", "Quantity", "number", "min='1'"),
      input("value", "Value", "number", "min='0'"),
    ], "Update order")}
  </div>` : "";
  renderTable("Orders", rows, ["number", "client", "product", "quantity", "due_date", "status", "value"], controls);
  const addForm = content.querySelector("#order-add-form");
  if (addForm) addForm.addEventListener("submit", event => {
    event.preventDefault();
    submitJson(addForm, "/orders", "POST", formValues(addForm));
  });
  const editForm = content.querySelector("#order-edit-form");
  if (editForm) editForm.addEventListener("submit", event => {
    event.preventDefault();
    const values = formValues(editForm);
    const number = values.number;
    delete values.number;
    submitJson(editForm, `/orders/${number}`, "PATCH", values);
  });
}

function renderTasks(rows) {
  const controls = canWrite() ? formPanel("Task update", "task-form", [
    input("task_index", "Task index", "number", "required min='0'"),
    input("assignee", "Assignee"),
    input("due_date", "Due date", "date"),
    optionalSelect("priority", "Priority", ["High", "Medium", "Low"]),
    optionalSelect("status", "Status", ["Open", "In Progress", "Completed", "Delayed"]),
  ], "Update task") : "";
  renderTable("Tasks", rows, ["index", "title", "order", "assignee", "due_date", "priority", "status"], controls);
  const form = content.querySelector("#task-form");
  if (form) form.addEventListener("submit", event => {
    event.preventDefault();
    const values = formValues(form);
    const taskIndex = values.task_index;
    delete values.task_index;
    submitJson(form, `/tasks/${taskIndex}`, "PATCH", values);
  });
}

function renderInventory(data) {
  const controls = canWrite() ? formPanel("Inventory update", "inventory-form", [
    input("raw_materials", "Raw materials", "number", "min='0'"),
    input("finished_goods", "Finished goods", "number", "min='0'"),
    input("low_stock_alerts", "Low stock alerts", "number", "min='0'"),
    input("total_items", "Total items", "number", "min='0'"),
    input("total_value", "Total value"),
    input("stock_in_today", "Stock in today", "number", "min='0'"),
    input("stock_out_today", "Stock out today", "number", "min='0'"),
  ], "Update inventory") : "";
  content.innerHTML = `<section class="stock-grid"><button class="stock-card stock-link" onclick="navigate('stock-details')"><p>Raw materials</p><strong>${data.raw_materials}</strong><small>Items in stock</small></button><article class="stock-card"><p>Finished goods</p><strong>${data.finished_goods}</strong><small>Items ready for dispatch</small></article><article class="stock-card"><p>Low stock alerts</p><strong style="color:var(--red)">${data.low_stock_alerts}</strong><small>Items need attention</small></article><button class="stock-card stock-link" onclick="navigate('stock-details')"><p>Stock details</p><strong>Open</strong><small>View material ledger</small></button></section>${controls}<section class="panel" style="margin-top:20px"><h2>Stock summary</h2><table class="data-table"><tbody><tr><td>Total items</td><td><b>${data.total_items}</b></td></tr><tr><td>Total stock value</td><td><b>${data.total_value}</b></td></tr><tr><td>Stock in today</td><td><b style="color:var(--green)">+${data.stock_in_today} items</b></td></tr><tr><td>Stock out today</td><td><b style="color:var(--red)">-${data.stock_out_today} items</b></td></tr></tbody></table></section>`;
  const form = content.querySelector("#inventory-form");
  if (form) form.addEventListener("submit", event => {
    event.preventDefault();
    submitJson(form, "/inventory", "PATCH", formValues(form));
  });
}

function renderStockDetails() {
  const transactions = [
    ["10 May 2024", "Stock In", "+25 Kg"],
    ["09 May 2024", "Stock Out", "-12 Kg"],
    ["08 May 2024", "Adjusted", "+5 Kg"],
  ];
  content.innerHTML = `<section class="stock-detail-page">
    <div class="stock-detail-toolbar">
      <input class="search" placeholder="Search materials..." aria-label="Search materials">
      <button class="filter-button" aria-label="Filter stock details">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M7 12h10M10 18h4"/></svg>
      </button>
    </div>
    <article class="stock-detail-card">
      <div class="stock-detail-title"><h2>MS Pipe 50</h2><span>Raw Material</span></div>
      <dl>
        <div><dt>Current Stock</dt><dd>100 Kg</dd></div>
        <div><dt>Reorder Level</dt><dd>50 Kg</dd></div>
        <div><dt>Unit</dt><dd>Kg</dd></div>
        <div><dt>Last Updated</dt><dd>10 May 2024 09:30 AM</dd></div>
      </dl>
    </article>
    <h2 class="stock-detail-heading">Transaction History</h2>
    <div class="stock-transactions">${transactions.map(([date, type, qty]) => `<div><b>${type}</b><span>${date}</span><strong>${qty}</strong></div>`).join("")}</div>
    <div class="stock-actions">
      <button><span>↗</span><b>Stock In</b></button>
      <button><span>⊙</span><b>Stock Out</b></button>
      <button><span>♻</span><b>Adjust Stock</b></button>
    </div>
  </section>`;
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
  ].filter(([, , page]) => canAccess(page));
  content.innerHTML = `<section class="report-grid">${reports.map(([name, label, page]) => `<button onclick="navigate('${page}')" class="report-card"><b>${name}</b><span>${label}</span></button>`).join("")}</section>`;
}

function renderProfile() {
  const user = state.user || { name: "John Doe", role: "Production Manager", email: "manager@factoryflow.com" };
  const initials = user.name.split(" ").map(part => part[0]).join("").slice(0, 2);
  content.innerHTML = `<section class="profile-panel"><div class="profile-avatar">${initials}</div><h2>${user.name}</h2><p class="muted">${user.title || user.role}</p><table class="data-table"><tbody><tr><td>Email</td><td><b>${user.email}</b></td></tr><tr><td>Role</td><td><b>${user.role}</b></td></tr><tr><td>Language</td><td><b>English</b></td></tr><tr><td>Workspace</td><td><b>FactoryFlow Demo</b></td></tr><tr><td>Version</td><td><b>1.0.0</b></td></tr></tbody></table></section>`;
}
