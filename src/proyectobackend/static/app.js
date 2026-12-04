const $ = (s) => document.querySelector(s),
  esc = (v) =>
    String(v ?? "").replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
const blank = () => ({
  clientes: [],
  vehiculos: [],
  ordenes: [],
  reparaciones: [],
});
let data = blank(),
  view = "ordenes",
  busy = false,
  user = null,
  access = "",
  refresh = "",
  renewing = null;
const money = (v) =>
    new Intl.NumberFormat("es-CL", {
      style: "currency",
      currency: "CLP",
    }).format(v),
  states = {
    pendiente: "Pendiente",
    en_reparacion: "En reparación",
    finalizada: "Finalizada",
  };
const config = {
  ordenes: {
    title: "Órdenes de trabajo",
    sub: "Organiza los trabajos y sigue el avance de tu taller.",
    add: "Nueva orden",
    path: "/ordenes-trabajo",
    heads: ["Orden / trabajo", "Vehículo", "Ingreso", "Estado", ""],
    fields: [
      ["vehiculo_id", "Vehículo", "vehicle"],
      ["fecha_ingreso", "Fecha de ingreso", "date"],
      ["descripcion_problema", "Problema", "text", 5],
      ["kilometraje_ingreso", "Kilometraje", "number"],
      ["estado", "Estado", "state"],
    ],
  },
  clientes: {
    title: "Clientes",
    sub: "Los datos de tus clientes, siempre a mano.",
    add: "Nuevo cliente",
    path: "/clientes",
    heads: ["Cliente", "Correo", "Teléfono", "Dirección", ""],
    fields: [
      ["nombre", "Nombre", "text", 2, 50],
      ["apellido", "Apellido", "text", 2, 50],
      ["email", "Correo", "email", 1, 255],
      ["telefono", "Teléfono", "text", 8, 15],
      ["direccion", "Dirección", "text", 3, 100],
    ],
  },
  vehiculos: {
    title: "Vehículos",
    sub: "Cada vehículo y su propietario en un solo lugar.",
    add: "Nuevo vehículo",
    path: "/vehiculos/",
    heads: ["Patente", "Vehículo", "Propietario", "Kilometraje", ""],
    fields: [
      ["patente", "Patente", "text", 6, 6],
      ["marca", "Marca", "text", 1],
      ["modelo", "Modelo", "text", 1],
      ["anio", "Año", "number", 1886, 2027],
      ["kilometraje", "Kilometraje", "number"],
      ["cliente_id", "Propietario", "client"],
    ],
  },
  reparaciones: {
    title: "Reparaciones",
    sub: "Registra el trabajo realizado y sus costos.",
    add: "Nueva reparación",
    path: "/reparaciones/",
    heads: ["Reparación", "Orden", "Fecha", "Costo", ""],
    fields: [
      ["orden_trabajo_id", "Orden de trabajo", "order"],
      ["descripcion", "Descripción", "text", 5],
      ["tipo", "Tipo de trabajo", "type"],
      ["costo", "Costo ($)", "number"],
      ["fecha", "Fecha", "date"],
    ],
  },
};
function client(id) {
  const c = data.clientes.find((x) => x.id === id);
  return c ? `${c.nombre} ${c.apellido}` : `Cliente #${id}`;
}
function vehicle(id) {
  const v = data.vehiculos.find((x) => x.id === id);
  return v ? `${v.patente} · ${v.marca} ${v.modelo}` : `Vehículo #${id}`;
}
function render() {
  if (!user) return;
  const c = config[view];
  $("#title").textContent = c.title;
  $("#subtitle").textContent = c.sub;
  $("#create").textContent = "+ " + c.add;
  $("#list-title").textContent = c.title;
  $("#filter").hidden = view !== "ordenes";
  document
    .querySelectorAll("[data-view]")
    .forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  $("#stats").innerHTML = [
    [
      "Órdenes activas",
      data.ordenes.filter((x) => x.estado !== "finalizada").length,
      "Trabajos en seguimiento",
    ],
    ["Clientes", data.clientes.length, "Personas registradas"],
    ["Vehículos", data.vehiculos.length, "Vehículos del taller"],
    [
      "Finalizadas",
      data.ordenes.filter((x) => x.estado === "finalizada").length,
      "Órdenes completadas",
    ],
  ]
    .map(
      ([a, b, c]) =>
        `<article class="stat"><span>${a}</span><strong>${b}</strong><em>${c}</em></article>`,
    )
    .join("");
  $("#thead").innerHTML =
    "<tr>" + c.heads.map((x) => `<th>${x}</th>`).join("") + "</tr>";
  const q = $("#search").value.toLowerCase();
  const rows = data[view].filter(
    (x) =>
      (
        JSON.stringify(x) +
        " " +
        (x.cliente_id ? client(x.cliente_id) : "") +
        " " +
        (x.vehiculo_id ? vehicle(x.vehiculo_id) : "")
      )
        .toLowerCase()
        .includes(q) &&
      (view !== "ordenes" ||
        !$("#filter").value ||
        x.estado === $("#filter").value),
  );
  $("#count").textContent = rows.length + " registros";
  $("#empty").hidden = !!rows.length;
  $("#tbody").innerHTML = rows
    .map((x) => {
      let cells;
      if (view === "ordenes")
        cells = [
          `<b>OT-${String(x.id).padStart(3, "0")}</b><small>${esc(x.descripcion_problema)}</small>`,
          esc(vehicle(x.vehiculo_id)),
          esc(x.fecha_ingreso),
          `<span class="badge ${esc(x.estado)}">${esc(states[x.estado] || x.estado)}</span>`,
        ];
      if (view === "clientes")
        cells = [
          `<b>${esc(x.nombre)} ${esc(x.apellido)}</b>`,
          esc(x.email),
          esc(x.telefono),
          esc(x.direccion),
        ];
      if (view === "vehiculos")
        cells = [
          `<b>${esc(x.patente)}</b>`,
          `${esc(x.marca)} ${esc(x.modelo)}<small>${esc(x.anio)}</small>`,
          esc(client(x.cliente_id)),
          esc(x.kilometraje.toLocaleString("es-CL")) + " km",
        ];
      if (view === "reparaciones")
        cells = [
          `${esc(x.descripcion)}<small>${esc(x.tipo)}</small>`,
          "OT-" + esc(x.orden_trabajo_id),
          esc(x.fecha),
          money(x.costo),
        ];
      return (
        "<tr>" +
        cells.map((t) => `<td>${t}</td>`).join("") +
        `<td><button class="edit" data-id="${x.id}">Editar</button> ${user.rol === "admin" && view !== "ordenes" ? `<button class="edit danger" data-delete="${x.id}">Eliminar</button>` : ""}</td></tr>`
      );
    })
    .join("");
}
function notify(t) {
  $("#notice").textContent = t;
}
function signedOut(message = "") {
  user = null;
  access = "";
  refresh = "";
  data = blank();
  $("#workspace").hidden = true;
  $("#login-screen").hidden = false;
  $("#login-error").textContent = message;
  $("#tbody").replaceChildren();
  $("#stats").replaceChildren();
  $("#identity").textContent = "";
  $("#login-form").reset();
  if ($("#modal").open) $("#modal").close();
}
async function responseData(r) {
  let payload = null;
  if (r.status !== 204) {
    try {
      payload = await r.json();
    } catch {}
  }
  if (!r.ok) {
    const details = payload?.error?.details
      ?.map((d) => d.loc?.slice(1).join(".") + ": " + d.msg)
      .join("\n");
    throw Error(details || payload?.error?.message || `Error HTTP ${r.status}`);
  }
  return payload;
}
async function renew() {
  if (!renewing) {
    renewing = (async () => {
      try {
        const r = await fetch("/auth/refresh", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: refresh }),
        });
        const tokens = await responseData(r);
        access = tokens.access_token;
        refresh = tokens.refresh_token;
      } catch (e) {
        signedOut("La sesión venció. Inicia sesión nuevamente.");
        throw e;
      } finally {
        renewing = null;
      }
    })();
  }
  return renewing;
}
async function request(path, method = "GET", body, retry = true) {
  let r;
  try {
    r = await fetch(path, {
      method,
      headers: {
        "Content-Type": "application/json",
        Authorization: "Bearer " + access,
      },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
  } catch {
    throw Error(
      "No se pudo conectar con la API. Revisa la conexión e intenta nuevamente.",
    );
  }
  if (r.status === 401 && retry && refresh) {
    await renew();
    return request(path, method, body, false);
  }
  if (r.status === 401) {
    signedOut("Tu sesión ya no es válida. Inicia sesión nuevamente.");
  }
  return responseData(r);
}
async function load() {
  const result = await Promise.all(
    Object.entries(config).map(async ([k, c]) => {
      let r = await request(
        c.path +
          (k === "clientes" || k === "ordenes" ? "?limite=100&pagina=1" : ""),
      );
      if (Array.isArray(r)) return [k, r];
      let items = r.items;
      for (let p = 2; p <= r.total_paginas; p++) {
        const next = await request(c.path + `?limite=100&pagina=${p}`);
        items = items.concat(next.items);
      }
      return [k, items];
    }),
  );
  data = Object.fromEntries(result);
  render();
}
function options(type) {
  if (type === "state") return Object.entries(states);
  if (type === "type")
    return [
      ["reparacion", "Reparación"],
      ["mantencion", "Mantención"],
      ["diagnostico", "Diagnóstico"],
    ];
  if (type === "client") return data.clientes.map((c) => [c.id, client(c.id)]);
  if (type === "vehicle")
    return data.vehiculos.map((v) => [v.id, vehicle(v.id)]);
  return data.ordenes.map((o) => [
    o.id,
    `OT-${o.id} · ${vehicle(o.vehiculo_id)}`,
  ]);
}
function editor(id) {
  if (!user) return;
  $("#save").textContent = "Guardar";
  const item = data[view].find((x) => x.id === id) || {};
  $("#modal-title").textContent = id ? "Editar registro" : config[view].add;
  $("#form-error").textContent = "";
  $("#fields").innerHTML = config[view].fields
    .filter(
      ([key]) => !(id && view === "reparaciones" && key === "orden_trabajo_id"),
    )
    .map(([key, label, type, min, max]) => {
      let val =
        item[key] ??
        (type === "date"
          ? new Date().toLocaleDateString("en-CA")
          : type === "number"
            ? "0"
            : "");
      let control;
      if (["state", "type", "client", "vehicle", "order"].includes(type)) {
        let opts = options(type);
        control = `<select name="${key}" required>${!opts.length ? '<option value="">Primero registra un elemento asociado</option>' : ""}${opts.map(([v, l]) => `<option value="${esc(v)}" ${String(v) === String(val) ? "selected" : ""} ${id && key === "estado" && item.estado === "finalizada" && v !== "finalizada" ? "disabled" : ""}>${esc(l)}</option>`).join("")}</select>`;
      } else
        control = `<input name="${key}" type="${type}" value="${esc(val)}" required ${type === "number" ? `min="${min ?? 0}" step="${key === "costo" ? "0.01" : "1"}" ${max ? 'max="' + max + '"' : ""}` : `${min ? 'minlength="' + min + '"' : ""} ${max ? 'maxlength="' + max + '"' : ""}`} ${key === "fecha" ? 'max="' + new Date().toLocaleDateString("en-CA") + '"' : ""}>`;
      return `<label>${label}${control}</label>`;
    })
    .join("");
  $("#form").onsubmit = async (e) => {
    e.preventDefault();
    if (busy) return;
    busy = true;
    $("#save").disabled = true;
    try {
      const body = Object.fromEntries(new FormData(e.target));
      for (const f of config[view].fields) {
        if (f[2] === "number" || f[0].endsWith("_id"))
          if (f[0] in body) body[f[0]] = Number(body[f[0]]);
      }
      if (body.patente) body.patente = body.patente.toUpperCase();
      const path = config[view].path.replace(/\/$/, "");
      await request(
        id ? path + "/" + id : config[view].path,
        id ? "PATCH" : "POST",
        body,
      );
      $("#modal").close();
      try {
        await load();
        notify("Registro guardado en la API.");
      } catch (err) {
        notify(
          "El registro fue guardado, pero no se pudo actualizar la lista. Pulsa Actualizar. " +
            err.message,
        );
      }
    } catch (err) {
      $("#form-error").textContent = err.message;
    } finally {
      busy = false;
      $("#save").disabled = false;
    }
  };
  $("#modal").showModal();
}
document.querySelectorAll("[data-view]").forEach(
  (b) =>
    (b.onclick = () => {
      view = b.dataset.view;
      $("#search").value = "";
      $("#filter").value = "";
      render();
    }),
);
$("#search").oninput = render;
$("#filter").onchange = render;
$("#create").onclick = () => editor();
$("#tbody").onclick = (e) => {
  const b = e.target.closest("[data-id]");
  if (b) editor(Number(b.dataset.id));
  const d = e.target.closest("[data-delete]");
  if (d) removeRecord(Number(d.dataset.delete));
};
$("#close").onclick = $("#cancel").onclick = () => {
  if (!busy) $("#modal").close();
};
$("#modal").addEventListener("cancel", (e) => {
  if (busy) e.preventDefault();
});
async function removeRecord(id) {
  if (user?.rol !== "admin" || view === "ordenes" || busy) return;
  $("#modal-title").textContent = "Eliminar registro";
  $("#save").textContent = "Eliminar";
  $("#fields").textContent =
    "¿Eliminar este registro? Esta acción se guardará en la base de datos.";
  $("#form-error").textContent = "";
  $("#form").onsubmit = async (e) => {
    e.preventDefault();
    if (busy) return;
    busy = true;
    $("#save").disabled = true;
    try {
      await request(config[view].path.replace(/\/$/, "") + "/" + id, "DELETE");
      $("#modal").close();
      try {
        await load();
        notify("Registro eliminado.");
      } catch (err) {
        notify("Registro eliminado. Pulsa Actualizar para recargar la lista.");
      }
    } catch (err) {
      $("#form-error").textContent = err.message;
    } finally {
      busy = false;
      $("#save").disabled = false;
    }
  };
  $("#modal").showModal();
}
$("#login-form").onsubmit = async (e) => {
  e.preventDefault();
  if (busy) return;
  busy = true;
  $("#login-submit").disabled = true;
  $("#login-error").textContent = "";
  try {
    const fields = new FormData(e.target);
    const r = await fetch("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: fields.get("email"),
        password: fields.get("password"),
      }),
    });
    const tokens = await responseData(r);
    access = tokens.access_token;
    refresh = tokens.refresh_token;
    user = await request("/auth/me");
    if (!["admin", "operador"].includes(user.rol))
      throw Error("Esta cuenta no tiene acceso al panel.");
    await load();
    $("#identity").textContent = user.email;
    $("#role").textContent =
      user.rol === "admin" ? "Administrador" : "Operador";
    $("#workspace").hidden = false;
    $("#login-screen").hidden = true;
    e.target.reset();
    notify(
      user.rol === "admin"
        ? "Sesión de administrador · Puedes consultar, crear, editar y eliminar registros."
        : "Sesión de operador · Puedes consultar, crear y editar registros.",
    );
  } catch (err) {
    signedOut(
      err instanceof TypeError
        ? "No se pudo conectar con la API."
        : err.message,
    );
  } finally {
    busy = false;
    $("#login-submit").disabled = false;
  }
};
$("#logout").onclick = async () => {
  if (busy) return;
  busy = true;
  try {
    await request("/auth/logout", "POST", { refresh_token: refresh }, false);
    signedOut("Sesión cerrada.");
  } catch (err) {
    notify(
      "No se pudo cerrar la sesión en el servidor. Intenta nuevamente. " +
        err.message,
    );
  } finally {
    busy = false;
  }
};
$("#reload").onclick = async () => {
  if (busy) return;
  busy = true;
  $("#reload").disabled = true;
  try {
    await load();
    notify("Datos actualizados desde la API.");
  } catch (err) {
    notify(err.message);
  } finally {
    busy = false;
    $("#reload").disabled = false;
  }
};
signedOut();
