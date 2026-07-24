/* =========================================================================
   Buscador de Distribuidores Progresol — versión 100% estática
   Toda la lógica que antes vivía en app.py (Flask) corre aquí en el navegador.
   Los datos vienen de data.json (generado con excel_a_json.py a partir del Excel).
   ========================================================================= */

const form = document.getElementById("form-busqueda");
const input = document.getElementById("input-busqueda");
const areaResultados = document.getElementById("area-resultados");
const btnBuscar = document.getElementById("btn-buscar");

const NOMINATIM_URL = "https://nominatim.openstreetmap.org/search";
const RADIO_MAXIMO_KM = 30;
const MAX_RESULTADOS = 20;

const PALABRAS_RELLENO = new Set([
  "progresol", "necesito", "un", "una", "por", "favor", "quiero",
  "muestrame", "busco", "buscar", "encontrar", "dame",
  "hay", "hola", "el", "la", "los", "las", "de", "del", "para", "mi",
]);

let DATOS = [];
let DATOS_LISTOS = false;
let RESULTADOS_ACTUALES = [];

// ---------------------------------------------------------------------
// Carga de datos
// ---------------------------------------------------------------------
async function cargarDatos() {
  try {
    const resp = await fetch("data.json");
    DATOS = await resp.json();
    DATOS_LISTOS = true;
  } catch (err) {
    console.error("No se pudo cargar data.json", err);
    renderMensaje(
      "No se pudieron cargar los datos de distribuidores (data.json). " +
      "Verifica que el archivo exista junto a index.html.",
      "error"
    );
  }
}

// ---------------------------------------------------------------------
// Normalización de texto (minúsculas, sin tildes) — igual que en Python
// ---------------------------------------------------------------------
function normalizar(texto) {
  if (texto === null || texto === undefined) return "";
  return texto
    .toString()
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "") // quita tildes/diacríticos
    .toLowerCase()
    .trim()
    .replace(/\s+/g, " ");
}

// ---------------------------------------------------------------------
// Interpretación de la consulta en lenguaje natural
// ---------------------------------------------------------------------
function extraerLugar(consulta) {
  const q = normalizar(consulta);

  const patronesCerca = [
    /cerca del\s+(.+)/,
    /cerca de la\s+(.+)/,
    /cerca de\s+(.+)/,
    /cercano a\s+(.+)/,
    /cercana a\s+(.+)/,
    /cerca\s+(.+)/,
  ];
  for (const patron of patronesCerca) {
    const m = q.match(patron);
    if (m) return m[1].trim().replace(/[?.!]+$/g, "");
  }

  // patrón "... en <lugar>" (toma la última ocurrencia de "en")
  const coincidencias = [...q.matchAll(/\ben\s+(.+)/g)];
  if (coincidencias.length > 0) {
    return coincidencias[coincidencias.length - 1][1].trim().replace(/[?.!]+$/g, "");
  }

  // si no hay patrón claro, quitar palabras de relleno y usar el resto
  const tokens = q.split(" ").filter((t) => !PALABRAS_RELLENO.has(t));
  return tokens.join(" ").trim().replace(/[?.!]+$/g, "");
}

// ---------------------------------------------------------------------
// Búsqueda por texto (distrito / provincia / departamento / nombre / dirección)
// ---------------------------------------------------------------------
function buscarPorTexto(lugarNormalizado) {
  if (!lugarNormalizado) return [];

  const enColumnasGeograficas = DATOS.filter(
    (r) =>
      normalizar(r.distrito).includes(lugarNormalizado) ||
      normalizar(r.provincia).includes(lugarNormalizado) ||
      normalizar(r.departamento).includes(lugarNormalizado)
  );
  if (enColumnasGeograficas.length > 0) return enColumnasGeograficas;

  return DATOS.filter(
    (r) =>
      normalizar(r.nombreComercial).includes(lugarNormalizado) ||
      normalizar(r.direccion).includes(lugarNormalizado)
  );
}

// ---------------------------------------------------------------------
// Geocodificación del lugar buscado, vía Nominatim (directo desde el navegador)
// ---------------------------------------------------------------------
async function geocodificarLugar(lugar) {
  const params = new URLSearchParams({
    q: `${lugar}, Peru`,
    format: "json",
    limit: "1",
    countrycodes: "pe",
  });
  try {
    const resp = await fetch(`${NOMINATIM_URL}?${params.toString()}`, {
      headers: { Accept: "application/json" },
    });
    if (!resp.ok) return null;
    const datos = await resp.json();
    if (datos.length > 0) {
      return { lat: parseFloat(datos[0].lat), lon: parseFloat(datos[0].lon) };
    }
  } catch (err) {
    console.error("Error geocodificando el lugar:", err);
  }
  return null;
}

function haversineKm(lat1, lon1, lat2, lon2) {
  const R = 6371;
  const rad = (g) => (g * Math.PI) / 180;
  const dLat = rad(lat2 - lat1);
  const dLon = rad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(rad(lat1)) * Math.cos(rad(lat2)) * Math.sin(dLon / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function buscarPorCercania(lat, lon) {
  const conCoordenadas = DATOS.filter((r) => r.lat !== null && r.lon !== null);
  const conDistancia = conCoordenadas
    .map((r) => ({ ...r, distanciaKm: haversineKm(lat, lon, r.lat, r.lon) }))
    .filter((r) => r.distanciaKm <= RADIO_MAXIMO_KM)
    .sort((a, b) => a.distanciaKm - b.distanciaKm)
    .slice(0, MAX_RESULTADOS);
  return conDistancia;
}

function hayCoordenadasDisponibles() {
  return DATOS.some((r) => r.lat !== null && r.lon !== null);
}

// ---------------------------------------------------------------------
// Render de resultados
// ---------------------------------------------------------------------
function escaparHtml(texto) {
  const div = document.createElement("div");
  div.textContent = texto ?? "";
  return div.innerHTML;
}

function urlGoogleMaps(item) {
  if (item.lat !== null && item.lon !== null && item.lat !== undefined && item.lon !== undefined) {
    return `https://www.google.com/maps/search/?api=1&query=${item.lat},${item.lon}`;
  }
  const direccionCompleta = [item.direccion, item.distrito, item.provincia, item.departamento, "Perú"]
    .filter(Boolean)
    .join(", ");
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(direccionCompleta)}`;
}

function normalizarNumeroWhatsapp(celular) {
  const digitos = (celular || "").replace(/\D/g, "");
  if (digitos.length === 9) return `51${digitos}`;
  return digitos;
}

function formatearNumeroParaCopiar(celular) {
  const digitos = (celular || "").replace(/\D/g, "");

  if (digitos.length === 9) {
    return `+51 ${digitos.slice(0, 3)} ${digitos.slice(3, 6)} ${digitos.slice(6)}`;
  }

  if (digitos.length === 11 && digitos.startsWith("51")) {
    return `+${digitos.slice(0, 2)} ${digitos.slice(2, 5)} ${digitos.slice(5, 8)} ${digitos.slice(8)}`;
  }

  if (digitos.length > 0) {
    return `+${digitos}`;
  }

  return "";
}

function generarTextoParaCopiar(resultados) {
  return resultados
    .map((item) => {
      const nombre = (item.nombreComercial || "Sin nombre").trim();
      const telefono = formatearNumeroParaCopiar(item.celular);
      return telefono ? `${nombre} - ${telefono}` : `${nombre} - sin número`;
    })
    .join("\n");
}

async function copiarNumerosAlPortapapeles(resultados) {
  const texto = generarTextoParaCopiar(resultados);

  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(texto);
      return true;
    }
  } catch (err) {
    console.error("No se pudo copiar con Clipboard API", err);
  }

  try {
    const areaTemporal = document.createElement("textarea");
    areaTemporal.value = texto;
    areaTemporal.setAttribute("readonly", "");
    areaTemporal.style.position = "fixed";
    areaTemporal.style.left = "-9999px";
    document.body.appendChild(areaTemporal);
    areaTemporal.select();
    document.execCommand("copy");
    document.body.removeChild(areaTemporal);
    return true;
  } catch (err) {
    console.error("No se pudo copiar usando fallback", err);
    return false;
  }
}

function tarjetaHTML(item) {
  const distancia =
    item.distanciaKm !== undefined
      ? `<span class="tarjeta-distancia">${item.distanciaKm.toFixed(1)} km</span>`
      : "";
  const celularLimpio = normalizarNumeroWhatsapp(item.celular);
  const whatsappUrl = celularLimpio ? `https://wa.me/${celularLimpio}` : "#";

  return `
    <article class="tarjeta">
      <div class="tarjeta-info">
        <h3 class="tarjeta-nombre">${escaparHtml(item.nombreComercial)}${distancia}</h3>
        <p class="tarjeta-direccion">${escaparHtml(item.direccion)}</p>
        <p class="tarjeta-ubicacion">${escaparHtml(item.distrito)}, ${escaparHtml(item.provincia)}, ${escaparHtml(item.departamento)}</p>
        <p class="tarjeta-celular">📞 <a href="${escaparHtml(whatsappUrl)}" target="_blank" rel="noopener noreferrer">${escaparHtml(item.celular)}</a></p>
      </div>
      <div class="tarjeta-acciones">
        <a class="boton-maps" href="${urlGoogleMaps(item)}" target="_blank" rel="noopener noreferrer">
          📍 Abrir en Google Maps
        </a>
      </div>
    </article>
  `;
}

function renderMensaje(texto, tipo = "info") {
  RESULTADOS_ACTUALES = [];
  const clase = tipo === "error" ? "mensaje-error" : "mensaje-info";
  areaResultados.innerHTML = `<p class="${clase}">${escaparHtml(texto)}</p>`;
}

function renderCargando() {
  RESULTADOS_ACTUALES = [];
  areaResultados.innerHTML = `<p class="mensaje-info">Buscando distribuidores...</p>`;
}

function renderResultados(resultados) {
  if (!resultados || resultados.length === 0) {
    renderMensaje("No se encontraron resultados.");
    return;
  }

  RESULTADOS_ACTUALES = resultados;
  const contador = `<p class="contador-resultados">${resultados.length} resultado${resultados.length === 1 ? "" : "s"} encontrado${resultados.length === 1 ? "" : "s"}</p>`;
  const botonCopiar = `<button type="button" id="btn-copiar-numeros" class="boton-copiar">Copiar números a portapapeles</button>`;
  const tarjetas = resultados.map(tarjetaHTML).join("");
  areaResultados.innerHTML = contador + botonCopiar + tarjetas;

  const btnCopiar = document.getElementById("btn-copiar-numeros");
  if (btnCopiar) {
    btnCopiar.addEventListener("click", async () => {
      const ok = await copiarNumerosAlPortapapeles(RESULTADOS_ACTUALES);
      btnCopiar.textContent = ok ? "¡Copiado!" : "No se pudo copiar";
      btnCopiar.disabled = true;
      window.setTimeout(() => {
        btnCopiar.textContent = "Copiar números a portapapeles";
        btnCopiar.disabled = false;
      }, 1800);
    });
  }
}

// ---------------------------------------------------------------------
// Flujo principal de búsqueda
// ---------------------------------------------------------------------
async function buscar(consulta) {
  renderCargando();
  btnBuscar.disabled = true;

  try {
    if (!DATOS_LISTOS) {
      renderMensaje("Los datos aún se están cargando, intenta de nuevo en un momento.");
      return;
    }

    const lugar = extraerLugar(consulta);
    const lugarNormalizado = normalizar(lugar);

    // 1) Coincidencia de texto (distrito / provincia / departamento / nombre / dirección)
    let resultados = buscarPorTexto(lugarNormalizado);
    if (resultados.length > 0) {
      renderResultados(resultados);
      return;
    }

    // 2) Si no hubo coincidencia, tratar el lugar como punto de referencia
    if (!lugarNormalizado) {
      renderMensaje("No se encontraron resultados.");
      return;
    }

    if (!hayCoordenadasDisponibles()) {
      renderMensaje(
        "No se encontraron distribuidores para ese distrito/provincia/departamento. " +
        "Para poder buscar por puntos de referencia (como 'Jockey Plaza'), primero " +
        "genera las coordenadas: corre 'python geocodificar.py' y luego " +
        "'python excel_a_json.py' para actualizar data.json."
      );
      return;
    }

    const ubicacion = await geocodificarLugar(lugar);
    if (!ubicacion) {
      renderMensaje("No se encontró ese lugar ni ningún distribuidor relacionado.");
      return;
    }

    resultados = buscarPorCercania(ubicacion.lat, ubicacion.lon);
    if (resultados.length === 0) {
      renderMensaje(`No se encontraron distribuidores cerca de '${lugar}'.`);
      return;
    }

    renderResultados(resultados);
  } catch (err) {
    console.error(err);
    renderMensaje("Ocurrió un error al buscar. Intenta de nuevo.", "error");
  } finally {
    btnBuscar.disabled = false;
  }
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  const consulta = input.value.trim();
  if (!consulta) {
    renderMensaje("Escribe algo para buscar, por ejemplo: 'Progresol en Ate'.");
    return;
  }
  buscar(consulta);
});

cargarDatos();
