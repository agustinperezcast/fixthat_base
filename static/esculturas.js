/* Galería de miniaturas leídas del repositorio público esculturas. */
(() => {
  "use strict";
  const CONTAINER_ID = "sculpture-gallery";
  const STATUS_ID = "sculpture-gallery-status";
  const IMAGE_API = "https://api.github.com/repos/agustinperezcast/esculturas/contents";
  const IMAGE_PREFIX = "https://raw.githubusercontent.com/agustinperezcast/esculturas/";
  const IMAGE_EXTENSIONS = /\.(jpe?g|png|gif|webp|avif)$/i;

  const getField = () => document.getElementById("Imagenes");
  const isPicker = container => container.dataset.picker === "true";
  const selectedUrls = () => (getField()?.value || "").split(/\r?\n/).map(url => url.trim()).filter(Boolean);

  function updateSelectedPreview() {
    const preview = document.getElementById("selected-image-preview");
    if (!preview) return;
    preview.replaceChildren();
    selectedUrls().forEach((url, index) => {
      const image = document.createElement("img");
      image.src = url;
      image.alt = `Imagen seleccionada ${index + 1}`;
      image.className = "selected-thumbnail";
      image.loading = "lazy";
      preview.appendChild(image);
    });
  }

  function setStatus(message) {
    const status = document.getElementById(STATUS_ID);
    if (status) status.textContent = message;
  }

  function makeCard(file, picker) {
    const imageUrl = file.download_url;
    const card = document.createElement(picker ? "button" : "article");
    card.className = picker ? "sculpture-card sculpture-choice" : "sculpture-card";
    if (picker) {
      card.type = "button";
      card.dataset.imageUrl = imageUrl;
      card.setAttribute("aria-pressed", String(selectedUrls().includes(imageUrl)));
      if (selectedUrls().includes(imageUrl)) card.classList.add("is-selected");
    }

    const image = document.createElement("img");
    image.src = imageUrl;
    image.alt = file.name;
    image.loading = "lazy";
    image.decoding = "async";
    image.className = "sculpture-thumbnail";

    const title = document.createElement("span");
    title.className = "sculpture-filename";
    title.textContent = file.name;
    card.append(image, title);

    if (!picker) {
      card.addEventListener("click", () => window.open(imageUrl, "_blank", "noopener,noreferrer"));
      card.tabIndex = 0;
      card.setAttribute("role", "link");
    }
    return card;
  }

  async function loadGallery() {
    const container = document.getElementById(CONTAINER_ID);
    if (!container) return;
    const picker = isPicker(container);
    try {
      const response = await fetch(IMAGE_API, { headers: { Accept: "application/vnd.github+json" } });
      if (!response.ok) throw new Error(`GitHub respondió con ${response.status}`);
      const files = (await response.json()).filter(file =>
        file.type === "file" && IMAGE_EXTENSIONS.test(file.name) && file.download_url?.startsWith(IMAGE_PREFIX)
      );
      container.replaceChildren();
      if (!files.length) {
        setStatus("No se encontraron imágenes");
        container.textContent = "No hay imágenes disponibles en el repositorio Esculturas.";
        return;
      }
      files.forEach(file => container.appendChild(makeCard(file, picker)));
      setStatus(`${files.length} ${files.length === 1 ? "imagen" : "imágenes"} disponibles`);
      updateSelectedPreview();
    } catch (error) {
      console.error("No se pudo cargar la galería de Esculturas:", error);
      setStatus("Galería no disponible");
      container.textContent = "No se pudieron cargar las imágenes. Comprueba tu conexión a Internet.";
    }
  }

  document.addEventListener("click", event => {
    const choice = event.target.closest(".sculpture-choice");
    if (!choice) return;
    const field = getField();
    if (!field) return;
    const url = choice.dataset.imageUrl;
    const urls = selectedUrls();
    const exists = urls.includes(url);
    const updated = exists ? urls.filter(item => item !== url) : [...urls, url];
    field.value = updated.join("\n");
    choice.classList.toggle("is-selected", !exists);
    choice.setAttribute("aria-pressed", String(!exists));
    updateSelectedPreview();
  });

  document.addEventListener("input", event => {
    if (event.target.id === "Imagenes") updateSelectedPreview();
  });

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", loadGallery);
  else loadGallery();
})();
