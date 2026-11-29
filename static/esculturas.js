/*
 * Galería de imágenes gestionadas en el repositorio esculturas.
 * No usa datos personales ni realiza operaciones de compra.
 */

(() => {
  "use strict";

  const GALLERY_CONTAINER_ID = "sculpture-gallery";
  const STATUS_ID = "sculpture-gallery-status";
  const REPOSITORY_API = "https://api.github.com/repos/agustinperezcast/esculturas/contents";

  function setStatus(message) {
    const status = document.getElementById(STATUS_ID);
    if (status) status.textContent = message;
  }

  function isImageFile(item) {
    return item.type === "file" && /\.(jpe?g|png|gif|webp|avif)$/i.test(item.name);
  }

  async function loadGallery() {
    const container = document.getElementById(GALLERY_CONTAINER_ID);
    if (!container) return;

    try {
      const response = await fetch(REPOSITORY_API, {
        headers: { "Accept": "application/vnd.github+json" }
      });

      if (!response.ok) {
        throw new Error(`GitHub respondió con ${response.status}`);
      }

      const entries = await response.json();
      const images = entries.filter(isImageFile);

      container.replaceChildren();

      if (!images.length) {
        setStatus("No se encontraron imágenes");
        container.innerHTML = '<p class="muted">Todavía no hay imágenes en el repositorio Esculturas.</p>';
        return;
      }

      for (const image of images) {
        const card = document.createElement("article");
        card.className = "sculpture-card";

        const link = document.createElement("a");
        link.href = image.download_url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";

        const picture = document.createElement("img");
        picture.src = image.download_url;
        picture.alt = "Imagen gestionada en Esculturas";
        picture.loading = "lazy";
        picture.decoding = "async";
        picture.referrerPolicy = "no-referrer";

        const title = document.createElement("h3");
        title.textContent = image.name;

        link.appendChild(picture);
        card.append(link, title);
        container.appendChild(card);
      }

      setStatus(`${images.length} ${images.length === 1 ? "imagen" : "imágenes"}`);
    } catch (error) {
      console.error("No se pudo cargar la galería de Esculturas:", error);
      setStatus("Galería no disponible");
      container.innerHTML = '<p class="muted">No fue posible consultar las imágenes. Comprueba tu conexión a Internet.</p>';
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", loadGallery);
  } else {
    loadGallery();
  }
})();
