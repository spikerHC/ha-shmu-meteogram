/*
 * SHMÚ Meteogram card – tabs with all SHMÚ charts of one location.
 *
 *   type: custom:shmu-meteogram-card
 *   location_id: 31444        # optional, default: first location found
 *   default_tab: ecmwf        # optional: ecmwf | ecmwf_eps | aladin | alaef
 *   title: Počasie            # optional
 *   entities:                 # optional, overrides auto-detection
 *     - image.shmu_banska_stiavnica_ecmwf_meteogram_10_dni
 *
 * Tap the chart to open it full size; the link below opens the page on shmu.sk.
 */

const ORDER = ["ecmwf", "ecmwf_eps", "aladin", "alaef"];
const LABELS = {
  ecmwf: "ECMWF 10 dní",
  ecmwf_eps: "ECMWF EPS",
  aladin: "ALADIN",
  alaef: "A-LAEF",
};
const HINTS = {
  ecmwf: "Globálny model ECMWF, predpoveď na 10 dní",
  ecmwf_eps: "Ansámbel ECMWF – rozptyl ukazuje neistotu predpovede",
  aladin: "Model ALADIN 4,5 km – najpresnejší na najbližšie 3 dni",
  alaef: "Ansámbel A-LAEF – neistota na najbližšie dni",
};

class ShmuMeteogramCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._tab = this._config.default_tab || null;
    this._lastKey = null;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
  }

  set hass(hass) {
    this._hass = hass;
    const entities = this._entities();
    // Re-render only when something relevant changed.
    const key = entities
      .map((e) => `${e.entity_id}|${e.attributes.entity_picture}|${e.state}`)
      .join(";") + `|${this._tab}`;
    if (key === this._lastKey) return;
    this._lastKey = key;
    this._render(entities);
  }

  _entities() {
    const hass = this._hass;
    if (!hass) return [];
    let list;
    if (Array.isArray(this._config.entities) && this._config.entities.length) {
      list = this._config.entities.map((id) => hass.states[id]).filter(Boolean);
    } else {
      list = Object.values(hass.states).filter(
        (s) => s.entity_id.startsWith("image.") && s.attributes.shmu_product
      );
      const wanted = this._config.location_id;
      const loc = wanted != null ? Number(wanted) : list[0]?.attributes.location_id;
      list = list.filter((s) => s.attributes.location_id === loc);
    }
    return list.sort(
      (a, b) =>
        ORDER.indexOf(a.attributes.shmu_product) - ORDER.indexOf(b.attributes.shmu_product)
    );
  }

  _render(entities) {
    const root = this.shadowRoot;
    if (!entities.length) {
      root.innerHTML = `<ha-card><div class="empty">Nenašiel som žiadne SHMÚ grafy. Pridaj integráciu SHMÚ Meteogram.</div></ha-card>`;
      return;
    }
    const products = entities.map((e) => e.attributes.shmu_product);
    if (!this._tab || !products.includes(this._tab)) this._tab = products[0];
    const current = entities.find((e) => e.attributes.shmu_product === this._tab);
    const attrs = current.attributes;
    const unavailable = current.state === "unavailable" || !attrs.entity_picture;
    const run = attrs.model_run ? new Date(attrs.model_run) : null;
    const runText = run
      ? `beh modelu ${run.toLocaleString("sk-SK", {
          day: "numeric",
          month: "numeric",
          hour: "2-digit",
          minute: "2-digit",
        })}`
      : "";
    // Friendly name is "<device> <chart>", e.g. "SHMÚ Banská Štiavnica ALADIN meteogram".
    const title =
      this._config.title ??
      (attrs.friendly_name || "").split(/ (?=ECMWF|ALADIN|A-LAEF)/)[0];

    root.innerHTML = `
      <style>
        ha-card { overflow: hidden; }
        .header { padding: 12px 16px 0; font-size: 1.2em; font-weight: 500; }
        .tabs { display: flex; gap: 4px; padding: 8px 12px; flex-wrap: wrap; }
        .tab {
          border: 1px solid var(--divider-color);
          background: none; color: var(--primary-text-color);
          border-radius: 16px; padding: 4px 12px; cursor: pointer; font: inherit;
        }
        .tab.active {
          background: var(--primary-color); border-color: var(--primary-color);
          color: var(--text-primary-color, #fff);
        }
        .chart { display: block; width: 100%; cursor: zoom-in; background: #fff; }
        .meta { display: flex; justify-content: space-between; gap: 8px;
          padding: 6px 16px 12px; font-size: 0.85em; color: var(--secondary-text-color); }
        .meta a { color: var(--primary-color); text-decoration: none; }
        .empty { padding: 16px; color: var(--secondary-text-color); }
      </style>
      <ha-card>
        ${title ? `<div class="header">${title}</div>` : ""}
        <div class="tabs">
          ${entities
            .map((e) => {
              const p = e.attributes.shmu_product;
              return `<button class="tab ${p === this._tab ? "active" : ""}" data-tab="${p}" title="${HINTS[p] || ""}">${LABELS[p] || p}</button>`;
            })
            .join("")}
        </div>
        ${
          unavailable
            ? `<div class="empty">Graf zatiaľ nie je k dispozícii.</div>`
            : `<img class="chart" src="${this._hass.hassUrl(attrs.entity_picture)}" alt="${LABELS[this._tab] || ""}">`
        }
        <div class="meta">
          <span>${HINTS[this._tab] || ""}${runText ? ` · ${runText}` : ""}</span>
          ${attrs.shmu_page ? `<a href="${attrs.shmu_page}" target="_blank" rel="noopener">shmu.sk ↗</a>` : ""}
        </div>
      </ha-card>`;

    root.querySelectorAll(".tab").forEach((btn) =>
      btn.addEventListener("click", () => {
        this._tab = btn.dataset.tab;
        this._lastKey = null;
        this.hass = this._hass;
      })
    );
    const img = root.querySelector(".chart");
    if (img) {
      img.addEventListener("click", () => {
        const ev = new Event("hass-more-info", { bubbles: true, composed: true });
        ev.detail = { entityId: current.entity_id };
        this.dispatchEvent(ev);
      });
    }
  }

  getCardSize() {
    return 8;
  }

  static getStubConfig() {
    return {};
  }
}

if (!customElements.get("shmu-meteogram-card")) {
  customElements.define("shmu-meteogram-card", ShmuMeteogramCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "shmu-meteogram-card",
    name: "SHMÚ Meteogram",
    description: "Grafy predpovede počasia SHMÚ (ECMWF, ALADIN, A-LAEF) v záložkách",
    preview: false,
  });
}
