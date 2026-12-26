(() => {
  const tablero = document.querySelector(".inicio-tablero");
  const documentos = document.getElementById("inicio-documentos");
  const detalle = document.getElementById("inicio-detalle");
  const estado = document.getElementById("inicio-estado");
  if (!documentos || !detalle) return;

  let consulta;

  function marcarIndicador(filtros) {
    for (const indicador of tablero.querySelectorAll("[data-tipo][data-filtro-inicio]")) {
      const actual = indicador.dataset.tipo === filtros.tipo
        && indicador.dataset.estado === filtros.estado;
      if (actual) indicador.setAttribute("aria-current", "true");
      else indicador.removeAttribute("aria-current");
    }
  }

  async function cargar(url, control) {
    consulta?.abort();
    const pendiente = new AbortController();
    consulta = pendiente;
    const parcial = new URL(url);
    parcial.searchParams.set("fragmento", "documentos");
    documentos.setAttribute("aria-busy", "true");
    estado.textContent = "";

    try {
      const respuesta = await fetch(parcial, { signal: pendiente.signal });
      if (respuesta.redirected) {
        window.location.assign(url);
        return;
      }
      if (!respuesta.ok) throw new Error("No se pudo cargar el listado");
      const html = new DOMParser().parseFromString(await respuesta.text(), "text/html");
      const fragmento = html.querySelector("[data-documentos-fragmento]");
      if (pendiente.signal.aborted) return;
      if (!fragmento || fragmento.hasAttribute("data-error")) {
        throw new Error("Listado no disponible");
      }

      const teniaFoco = documentos.contains(document.activeElement);
      if (detalle.open) detalle.close();
      documentos.replaceChildren(fragmento);
      marcarIndicador(fragmento.dataset);
      if (teniaFoco && control) {
        documentos.querySelector(control)?.focus({ preventScroll: true });
      }

      history.replaceState(null, "", url);
      estado.textContent = documentos.querySelector("[data-recuento]").textContent;
      estado.classList.remove("inicio-estado-error");
    } catch (error) {
      if (pendiente.signal.aborted) return;
      estado.textContent = "No se pudo actualizar la tabla. Vuelve a intentar.";
      estado.classList.add("inicio-estado-error");
    } finally {
      if (consulta === pendiente) documentos.removeAttribute("aria-busy");
    }
  }

  tablero.addEventListener("click", (event) => {
    if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey
        || event.shiftKey || event.altKey) return;

    const folio = event.target.closest("a[data-vista-rapida]");
    if (folio && window.baseDialogs) {
      const contenido = folio.nextElementSibling.content.cloneNode(true);
      event.preventDefault();
      detalle.querySelector("#inicio-detalle-tipo").textContent = folio.dataset.vistaRapida;
      detalle.querySelector("#inicio-detalle-titulo").textContent = folio.textContent.trim();
      detalle.querySelector(".inicio-detalle-cuerpo").replaceChildren(contenido);
      window.baseDialogs.open(detalle, folio);
      detalle.scrollTop = 0;
      return;
    }

    const filtro = event.target.closest("a[data-filtro-inicio]");
    if (!filtro) return;
    event.preventDefault();
    const clave = filtro.dataset.control;
    cargar(filtro.href, clave ? '[data-control="' + clave + '"]' : null);
  });

  documentos.addEventListener("submit", (event) => {
    if (!event.target.matches(".inicio-filtros")) return;
    event.preventDefault();
    const url = new URL(event.target.action);
    url.search = new URLSearchParams(new FormData(event.target));
    cargar(url, '[name="q"]');
  });
})();
