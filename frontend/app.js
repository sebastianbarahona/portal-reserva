let csrfToken = null;
let currentUser = null;
let selectedDuration = 30;
let selectedSlot = null;
let auditoriums = [];
let portalSettings = {opening_time: "08:00", closing_time: "22:00"};
let allCalendarMode = "day";

const $ = id => document.getElementById(id);
const notice = message => { $("notice").textContent = message || ""; };
const pad = value => String(value).padStart(2, "0");
const dateValue = value => `${value.getFullYear()}-${pad(value.getMonth() + 1)}-${pad(value.getDate())}`;
const timeValue = value => `${pad(value.getHours())}:${pad(value.getMinutes())}`;
const fullDate = value => new Intl.DateTimeFormat("es-CL", {weekday: "long", day: "numeric", month: "long", year: "numeric"}).format(value);
const monthName = value => new Intl.DateTimeFormat("es-CL", {month: "long", year: "numeric"}).format(value);
const dayName = value => new Intl.DateTimeFormat("es-CL", {weekday: "short"}).format(value).replace(".", "");
const roomName = id => auditoriums.find(room => room.id === Number(id))?.name || `Auditorio ${id}`;
const capacityLabel = room => room.capacity ? `${room.name} (máx. ${room.capacity} personas)` : `${room.name} (capacidad pendiente)`;
const localDateTime = timestamp => new Date(timestamp * 1000).toLocaleString("es-CL", {dateStyle: "medium", timeStyle: "short"});
const localTime = timestamp => new Date(timestamp * 1000).toLocaleTimeString("es-CL", {hour: "2-digit", minute: "2-digit"});

async function api(path, options = {}) {
  const headers = {...(options.headers || {})};
  if (csrfToken && options.method && options.method !== "GET") headers["X-CSRF-Token"] = csrfToken;
  const response = await fetch(`/api${path}`, {...options, headers, credentials: "same-origin"});
  if (!response.ok) { const body = await response.json().catch(() => ({})); throw new Error(body.error?.message || "No fue posible completar la operación."); }
  return response.status === 204 ? null : response.json();
}

function localIso(date, time) {
  const value = new Date(`${date}T${time}:00`), offset = -value.getTimezoneOffset(), sign = offset >= 0 ? "+" : "-", absolute = Math.abs(offset);
  return `${date}T${time}:00${sign}${pad(Math.floor(absolute / 60))}:${pad(absolute % 60)}`;
}
function toMinutes(time) { const [hour, minute] = time.split(":").map(Number); return hour * 60 + minute; }
function fromMinutes(minutes) { return `${pad(Math.floor(minutes / 60))}:${pad(minutes % 60)}`; }
function addMinutes(time, minutes) { return fromMinutes(toMinutes(time) + minutes); }
function slots() { const result = []; for (let minute = toMinutes(portalSettings.opening_time); minute < toMinutes(portalSettings.closing_time); minute += 30) result.push(fromMinutes(minute)); return result; }
function dateAt(date, time) { return new Date(`${date}T${time}:00`); }
function slotIsOccupied(blocks, room, date, time, duration = 30) { const start = dateAt(date, time).getTime() / 1000, end = start + duration * 60; return blocks.some(block => block.auditorium_id === Number(room) && block.starts_at < end && block.ends_at > start); }
function rangeForMonth(monthValue) { const first = new Date(`${monthValue}-01T12:00:00`), next = new Date(first.getFullYear(), first.getMonth() + 1, 1, 12); return {first, next}; }

function setSelectOptions(data) {
  const bookingValue = $("auditorium").value, allValue = $("all-calendar-auditorium").value;
  const options = data.map(room => `<option value="${room.id}">${capacityLabel(room)}</option>`).join("");
  $("auditorium").innerHTML = options;
  $("all-calendar-auditorium").innerHTML = '<option value="">Todos los auditorios</option>' + options;
  $("auditorium").value = data.some(room => String(room.id) === bookingValue) ? bookingValue : String(data[0]?.id || "");
  $("all-calendar-auditorium").value = data.some(room => String(room.id) === allValue) ? allValue : "";
}
async function refreshBase() {
  const [rooms, settings] = await Promise.all([api("/auditoriums"), api("/settings")]);
  auditoriums = rooms.auditoriums;
  portalSettings = settings.settings;
  setSelectOptions(auditoriums);
  await bookingAvailability();
}

async function bookingAvailability() {
  const date = $("date").value, room = $("auditorium").value;
  if (!date || !room) return;
  $("slot-status").textContent = "Buscando bloques disponibles…";
  const next = new Date(`${date}T12:00:00`); next.setDate(next.getDate() + 1);
  const data = await api(`/availability?from=${encodeURIComponent(localIso(date, "00:00"))}&to=${encodeURIComponent(localIso(dateValue(next), "00:00"))}&auditorium_id=${room}`);
  if (!(selectedSlot && selectedSlot.date === date && selectedSlot.room === Number(room) && !slotIsOccupied(data.blocks, room, date, selectedSlot.time, selectedDuration))) selectedSlot = null;
  renderSlotGrid(data.blocks);
}
function renderSlotGrid(blocks) {
  const date = $("date").value, room = $("auditorium").value, now = new Date(), closing = toMinutes(portalSettings.closing_time);
  $("slot-grid").innerHTML = slots().map(time => {
    const end = addMinutes(time, selectedDuration), past = dateAt(date, time) <= now, outsideHours = toMinutes(end) > closing, reserved = !past && !outsideHours && slotIsOccupied(blocks, room, date, time, selectedDuration), unavailable = past || outsideHours || reserved;
    const selected = selectedSlot?.date === date && selectedSlot?.room === Number(room) && selectedSlot?.time === time;
    const state = past || outsideHours ? "unavailable" : reserved ? "occupied" : "available", label = past || outsideHours ? "No disponible" : reserved ? "Ocupado" : selected ? "Seleccionado" : "Disponible";
    return `<button type="button" class="slot ${state}${selected ? " selected" : ""}" data-slot="${time}" ${unavailable ? "disabled" : ""} aria-pressed="${selected}"><strong>${time}–${end}</strong><span>${label}</span></button>`;
  }).join("");
  $("slot-status").textContent = selectedSlot ? `Bloque elegido: ${selectedSlot.time}–${addMinutes(selectedSlot.time, selectedDuration)}.` : `Elige uno de los bloques de ${selectedDuration} minutos.`;
  $("booking-summary").textContent = selectedSlot ? `Reserva preparada: ${roomName(selectedSlot.room)} · ${selectedSlot.date} · ${selectedSlot.time}–${addMinutes(selectedSlot.time, selectedDuration)} · ${selectedDuration} minutos.` : "Aún no has seleccionado un horario.";
  $("reserve-button").disabled = !selectedSlot;
}
function setDuration(duration, refresh = true) {
  selectedDuration = Number(duration); selectedSlot = null;
  document.querySelectorAll("[data-duration]").forEach(button => { const active = Number(button.dataset.duration) === selectedDuration; button.classList.toggle("active", active); button.classList.toggle("quiet", !active); button.setAttribute("aria-pressed", String(active)); });
  if (refresh) bookingAvailability().catch(error => notice(error.message));
}

function reservationCard(item, type) {
  const status = type === "history" ? (item.status === "cancelled" ? "Cancelada" : "Realizada") : type === "current" ? "En curso" : "Próxima";
  const cancel = type === "upcoming" && item.status === "active" ? `<button data-cancel="${item.id}">Cancelar</button>` : "";
  return `<article class="reservation ${item.status === "cancelled" ? "cancelled" : ""}"><strong>${roomName(item.auditorium_id)}</strong>${cancel}<br><span class="reservation-meta">${localDateTime(item.starts_at)}–${localTime(item.ends_at)} · ${status}</span><br>${item.purpose}</article>`;
}
function renderReservationList(id, items, type, empty) { $(id).innerHTML = items.length ? items.map(item => reservationCard(item, type)).join("") : `<p>${empty}</p>`; }
function queryRange() { const now = new Date(), from = new Date(now); from.setFullYear(from.getFullYear() - 1); const to = new Date(now); to.setFullYear(to.getFullYear() + 1); return {from, to}; }
async function refreshMyAgenda() {
  const {from, to} = queryRange(), base = `from=${encodeURIComponent(localIso(dateValue(from), "00:00"))}&to=${encodeURIComponent(localIso(dateValue(to), "00:00"))}`;
  const [upcoming, current, history] = await Promise.all([api(`/reservations?${base}&phase=upcoming`), api(`/reservations?${base}&phase=current`), api(`/reservations?${base}&phase=history`)]);
  renderReservationList("upcoming-reservations", upcoming.reservations, "upcoming", "No tienes reservas futuras.");
  renderReservationList("current-reservations", current.reservations, "current", "No tienes reservas en curso.");
  renderReservationList("history-reservations", history.reservations, "history", "Aún no tienes reservas en el historial.");
  await renderMyMonth();
}
function renderMonth(containerId, titleId, records, first, emptyMessage) {
  const year = first.getFullYear(), month = first.getMonth(), days = new Date(year, month + 1, 0).getDate(), leading = (new Date(year, month, 1).getDay() + 6) % 7;
  const cells = Array.from({length: leading}, () => '<div class="month-day empty" aria-hidden="true"></div>');
  for (let day = 1; day <= days; day += 1) {
    const date = new Date(year, month, day, 12), stamp = dateValue(date), dayRecords = records.filter(item => dateValue(new Date(item.starts_at * 1000)) === stamp);
    const details = dayRecords.map(item => { const completed = item.ends_at <= Math.floor(Date.now() / 1000) && (item.status === undefined || item.status === "active"); return `<span class="month-detail${completed ? " completed" : ""}">${roomName(item.auditorium_id)} · ${localTime(item.starts_at)}–${localTime(item.ends_at)}</span>`; }).join("");
    cells.push(`<article class="month-day ${dayRecords.length ? "has-reservations" : ""}"><span>${dayName(date)}</span><strong>${day}</strong>${details ? `<div class="month-details">${details}</div>` : '<small>Sin reservas</small>'}</article>`);
  }
  $(titleId).textContent = `Vista mensual · ${monthName(first)}`;
  $(containerId).innerHTML = records.length ? `<div class="month-grid">${cells.join("")}</div>` : `<p>${emptyMessage}</p>`;
}
async function renderMyMonth() {
  const {first, next} = rangeForMonth($("my-calendar-date").value);
  const data = await api(`/reservations?from=${encodeURIComponent(localIso(dateValue(first), "00:00"))}&to=${encodeURIComponent(localIso(dateValue(next), "00:00"))}`);
  renderMonth("my-calendar-results", "my-calendar-title", data.reservations, first, "No tienes reservas durante este mes.");
}

function updateAllSwitch() {
  const month = allCalendarMode === "month";
  [["all-day-view", !month], ["all-month-view", month]].forEach(([id, active]) => { $(id).classList.toggle("active", active); $(id).classList.toggle("quiet", !active); $(id).setAttribute("aria-pressed", String(active)); });
}
function renderAllCurrent(blocks) {
  const now = Math.floor(Date.now() / 1000);
  $("all-auditoriums").innerHTML = auditoriums.map(room => {
    const occupied = blocks.some(block => block.auditorium_id === room.id && block.starts_at <= now && block.ends_at > now);
    return `<article class="auditorium"><strong>${room.name}</strong><small>${room.capacity ? `Máx. ${room.capacity} personas` : "Capacidad pendiente"}</small><span class="${occupied ? "occupied" : "available"}">${occupied ? "Ocupado ahora" : "Disponible ahora"}</span></article>`;
  }).join("");
}
function renderAllDay(blocks, date, roomFilter) {
  const rooms = roomFilter ? auditoriums.filter(room => room.id === Number(roomFilter)) : auditoriums;
  $("all-calendar-title").textContent = `Agenda diaria · ${fullDate(new Date(`${date}T12:00:00`))}`;
  const rows = slots().map(time => `<tr><th scope="row">${time}</th>${rooms.map(room => { const past = dateAt(date, time) <= new Date(), reserved = !past && slotIsOccupied(blocks, room.id, date, time), state = past ? "unavailable" : reserved ? "occupied" : "available", label = past ? "No disponible" : reserved ? "Ocupado" : "Disponible"; return `<td><span class="agenda-slot ${state}">${label}</span></td>`; }).join("")}</tr>`).join("");
  $("all-calendar-results").innerHTML = `<div class="agenda-scroll"><table class="agenda-table"><thead><tr><th scope="col">Hora</th>${rooms.map(room => `<th scope="col">${room.name}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></div>`;
}
async function refreshAllReservations() {
  if (currentUser?.role !== "admin") return;
  const reference = $("all-calendar-date").value, room = $("all-calendar-auditorium").value;
  const today = dateValue(new Date()), tomorrow = new Date(`${today}T12:00:00`); tomorrow.setDate(tomorrow.getDate() + 1);
  const statusData = await api(`/availability?from=${encodeURIComponent(localIso(today, "00:00"))}&to=${encodeURIComponent(localIso(dateValue(tomorrow), "00:00"))}`);
  renderAllCurrent(statusData.blocks);
  let first, next;
  if (allCalendarMode === "month") ({first, next} = rangeForMonth(reference.slice(0, 7))); else { first = new Date(`${reference}T12:00:00`); next = new Date(first); next.setDate(next.getDate() + 1); }
  const data = await api(`/availability?from=${encodeURIComponent(localIso(dateValue(first), "00:00"))}&to=${encodeURIComponent(localIso(dateValue(next), "00:00"))}${room ? `&auditorium_id=${room}` : ""}`);
  updateAllSwitch();
  if (allCalendarMode === "month") renderMonth("all-calendar-results", "all-calendar-title", data.blocks, first, "No hay reservas activas durante este mes."); else renderAllDay(data.blocks, dateValue(first), room);
}

async function refreshAdmin() {
  if (currentUser?.role !== "admin") return;
  const users = await api("/admin/users");
  $("users").innerHTML = users.users.map(user => `<article class="reservation user-row"><strong>${user.email}</strong><div class="row-actions"><select data-role-for="${user.id}" aria-label="Rol de ${user.email}"><option value="user" ${user.role === "user" ? "selected" : ""}>Usuario</option><option value="admin" ${user.role === "admin" ? "selected" : ""}>Administrador</option></select><button data-role-save="${user.id}" class="quiet">Guardar rol</button><button data-password-reset="${user.id}" class="quiet">Restablecer clave</button><button data-user="${user.id}" data-active="${user.active}">${user.active ? "Desactivar" : "Activar"}</button>${user.id !== currentUser.id ? `<button data-user-delete="${user.id}" class="danger">Eliminar</button>` : ""}</div><br><span>${user.active ? "Activa" : "Desactivada"}</span></article>`).join("");
}
async function refreshConfiguration() {
  if (currentUser?.role !== "admin") return;
  const [settings, rooms] = await Promise.all([api("/admin/settings"), api("/admin/auditoriums")]);
  $("opening-time").value = settings.settings.opening_time; $("closing-time").value = settings.settings.closing_time;
  const active = rooms.auditoriums.filter(room => room.active).length;
  $("auditorium-count").textContent = `${active} activos de ${rooms.auditoriums.length} registrados.`;
  $("admin-auditoriums").innerHTML = rooms.auditoriums.map(room => `<article class="reservation auditorium-row ${room.active ? "" : "cancelled"}"><label>Nombre<input value="${room.name}" maxlength="80" data-auditorium-name="${room.id}"></label><label class="capacity-input">Capacidad máxima<input type="number" min="1" max="10000" step="1" value="${room.capacity || ""}" placeholder="Pendiente" data-auditorium-capacity="${room.id}"></label><div class="row-actions"><button class="quiet" data-auditorium-save="${room.id}">Guardar</button><button data-auditorium-active="${room.id}" data-active="${room.active}">${room.active ? "Desactivar" : "Activar"}</button></div></article>`).join("");
}

function showView(view) {
  document.querySelectorAll("[role=tab]").forEach(tab => { const active = tab.dataset.view === view; tab.setAttribute("aria-selected", String(active)); tab.tabIndex = active ? 0 : -1; });
  ["reserve", "agenda", "all", "users", "settings"].forEach(name => { $(`panel-${name}`).hidden = name !== view; });
  if (view === "agenda") refreshMyAgenda().catch(error => notice(error.message));
  if (view === "all") refreshAllReservations().catch(error => notice(error.message));
  if (view === "users") refreshAdmin().catch(error => notice(error.message));
  if (view === "settings") refreshConfiguration().catch(error => notice(error.message));
}
async function showPortal(user) {
  currentUser = user; $("login-panel").hidden = true; $("portal").hidden = false; $("logout").hidden = false;
  $("greeting").textContent = user.email; $("role").textContent = user.role === "admin" ? "Administrador" : "Usuario";
  ["tab-all", "tab-users", "tab-settings"].forEach(id => { $(id).hidden = user.role !== "admin"; });
  const today = dateValue(new Date()); $("date").value = today; $("all-calendar-date").value = today; $("my-calendar-date").value = today.slice(0, 7);
  await refreshBase(); showView("reserve");
}
async function csrf() { csrfToken = (await api("/auth/csrf")).csrf_token; }

function initializeDurationAndAvailabilityLegend() {
  const durationGroup = document.querySelector(".duration-picker [role=group]");
  durationGroup.insertAdjacentHTML("beforeend", '<button type="button" class="duration quiet" data-duration="90" aria-pressed="false">90 min (1.5 h)</button><button type="button" class="duration quiet" data-duration="120" aria-pressed="false">120 min (2 h)</button>');
  document.querySelector(".duration-picker p").textContent = "Elige una duración entre 30 minutos y 2 horas.";
  document.querySelector("#panel-reserve .legend").insertAdjacentHTML("beforeend", '<span><i class="swatch unavailable"></i>No disponible</span>');
  document.querySelector("#panel-all .calendar-legend").insertAdjacentHTML("beforeend", '<span><i class="swatch unavailable"></i>No disponible</span>');
}

initializeDurationAndAvailabilityLegend();

$("login-form").addEventListener("submit", async event => { event.preventDefault(); try { await csrf(); const data = await api("/auth/login", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({email: $("email").value, password: $("password").value})}); csrfToken = data.csrf_token; await showPortal(data.user); notice(""); } catch (error) { notice(error.message); } });
$("reservation-form").addEventListener("submit", async event => { event.preventDefault(); if (!selectedSlot) { notice("Selecciona primero un bloque disponible."); return; } try { await api("/reservations", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({auditorium_id: selectedSlot.room, starts_at: localIso(selectedSlot.date, selectedSlot.time), ends_at: localIso(selectedSlot.date, addMinutes(selectedSlot.time, selectedDuration)), purpose: $("purpose").value})}); notice("Reserva creada correctamente."); $("purpose").value = ""; selectedSlot = null; await refreshBase(); } catch (error) { notice(error.message); } });
$("reserve-refresh").addEventListener("click", () => refreshBase().catch(error => notice(error.message)));
$("agenda-refresh").addEventListener("click", () => refreshMyAgenda().catch(error => notice(error.message)));
$("my-calendar-refresh").addEventListener("click", () => renderMyMonth().catch(error => notice(error.message)));
$("all-refresh").addEventListener("click", () => refreshAllReservations().catch(error => notice(error.message)));
$("all-calendar-refresh").addEventListener("click", () => refreshAllReservations().catch(error => notice(error.message)));
$("all-day-view").addEventListener("click", () => { allCalendarMode = "day"; refreshAllReservations().catch(error => notice(error.message)); });
$("all-month-view").addEventListener("click", () => { allCalendarMode = "month"; refreshAllReservations().catch(error => notice(error.message)); });
$("date").addEventListener("change", () => { selectedSlot = null; bookingAvailability().catch(error => notice(error.message)); });
$("auditorium").addEventListener("change", () => { selectedSlot = null; bookingAvailability().catch(error => notice(error.message)); });
document.querySelectorAll("[data-duration]").forEach(button => button.addEventListener("click", () => setDuration(button.dataset.duration)));
$("sections-nav").addEventListener("click", event => { const tab = event.target.closest("[role=tab]"); if (tab) showView(tab.dataset.view); });
$("sections-nav").addEventListener("keydown", event => { if (!["ArrowUp", "ArrowDown", "Home", "End", "Enter", " "].includes(event.key)) return; const tabs = [...document.querySelectorAll("[role=tab]")].filter(tab => !tab.hidden); let index = tabs.indexOf(document.activeElement); if (event.key === "ArrowUp") index = (index - 1 + tabs.length) % tabs.length; if (event.key === "ArrowDown") index = (index + 1) % tabs.length; if (event.key === "Home") index = 0; if (event.key === "End") index = tabs.length - 1; if (["ArrowUp", "ArrowDown", "Home", "End"].includes(event.key)) { event.preventDefault(); tabs[index].focus(); showView(tabs[index].dataset.view); } if (["Enter", " "].includes(event.key)) { event.preventDefault(); showView(document.activeElement.dataset.view); } });
$("user-form").addEventListener("submit", async event => { event.preventDefault(); try { await api("/admin/users", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({email: $("new-email").value, password: $("new-password").value, role: $("new-role").value})}); event.target.reset(); notice("Cuenta creada correctamente."); await refreshAdmin(); } catch (error) { notice(error.message); } });
$("settings-form").addEventListener("submit", async event => { event.preventDefault(); try { const data = await api("/admin/settings", {method: "PATCH", headers: {"Content-Type": "application/json"}, body: JSON.stringify({opening_time: $("opening-time").value, closing_time: $("closing-time").value})}); portalSettings = data.settings; selectedSlot = null; await bookingAvailability(); notice("Horario actualizado correctamente."); } catch (error) { notice(error.message); } });
$("auditorium-form").addEventListener("submit", async event => { event.preventDefault(); try { await api("/admin/auditoriums", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({name: $("new-auditorium-name").value, capacity: Number($("new-auditorium-capacity").value)})}); event.target.reset(); await refreshBase(); await refreshConfiguration(); notice("Auditorio creado correctamente."); } catch (error) { notice(error.message); } });
document.addEventListener("click", async event => {
  if (event.target.closest("[data-slot]")) { const button = event.target.closest("[data-slot]"); selectedSlot = {room: Number($("auditorium").value), date: $("date").value, time: button.dataset.slot}; bookingAvailability().catch(error => notice(error.message)); }
  if (event.target.dataset.cancel) try { await api(`/reservations/${event.target.dataset.cancel}/cancel`, {method: "POST", headers: {"Content-Type": "application/json"}, body: "{}"}); await refreshMyAgenda(); notice("Reserva cancelada."); } catch (error) { notice(error.message); }
  if (event.target.dataset.user) try { await api(`/admin/users/${event.target.dataset.user}`, {method: "PATCH", headers: {"Content-Type": "application/json"}, body: JSON.stringify({active: event.target.dataset.active !== "true"})}); await refreshAdmin(); } catch (error) { notice(error.message); }
  if (event.target.dataset.passwordReset) { const password = window.prompt("Ingresa la nueva contraseña temporal (mínimo 12 caracteres):"); if (password) try { await api(`/admin/users/${event.target.dataset.passwordReset}`, {method: "PATCH", headers: {"Content-Type": "application/json"}, body: JSON.stringify({password})}); await refreshAdmin(); notice("Contraseña restablecida; las sesiones de esa cuenta se cerraron."); } catch (error) { notice(error.message); } }
  if (event.target.dataset.userDelete && window.confirm("¿Eliminar definitivamente esta cuenta? Solo es posible si no tiene reservas ni registros de auditoría.")) try { await api(`/admin/users/${event.target.dataset.userDelete}`, {method: "DELETE"}); await refreshAdmin(); notice("Cuenta eliminada correctamente."); } catch (error) { notice(error.message); }
  if (event.target.dataset.roleSave) try { const id = event.target.dataset.roleSave, role = document.querySelector(`[data-role-for="${id}"]`).value; await api(`/admin/users/${id}`, {method: "PATCH", headers: {"Content-Type": "application/json"}, body: JSON.stringify({role})}); await refreshAdmin(); notice("Privilegios actualizados."); } catch (error) { notice(error.message); }
  if (event.target.dataset.auditoriumSave) try { const id = event.target.dataset.auditoriumSave, name = document.querySelector(`[data-auditorium-name="${id}"]`).value, capacity = Number(document.querySelector(`[data-auditorium-capacity="${id}"]`).value); await api(`/admin/auditoriums/${id}`, {method: "PATCH", headers: {"Content-Type": "application/json"}, body: JSON.stringify({name, capacity})}); await refreshBase(); await refreshConfiguration(); notice("Auditorio actualizado."); } catch (error) { notice(error.message); }
  if (event.target.dataset.auditoriumActive) try { const id = event.target.dataset.auditoriumActive; await api(`/admin/auditoriums/${id}`, {method: "PATCH", headers: {"Content-Type": "application/json"}, body: JSON.stringify({active: event.target.dataset.active !== "true"})}); await refreshBase(); await refreshConfiguration(); notice("Estado del auditorio actualizado."); } catch (error) { notice(error.message); }
});
$("logout").addEventListener("click", async () => { try { await api("/auth/logout", {method: "POST"}); location.reload(); } catch (error) { notice(error.message); } });
