import { describe, expect, it } from "vitest";
import { formatBytes, formatSeconds, reportText, serviceWorkerLines, timingLines } from "./diagnostics";

describe("formatBytes", () => {
  it.each([
    [0, "0 o"],
    [1023, "1023 o"],
    [1024, "1 Ko"],
    [131072, "128 Ko"],
    [9597892, "9,2 Mo"],
  ])("%d bytes -> %s", (bytes, text) => {
    expect(formatBytes(bytes)).toBe(text);
  });
});

describe("formatSeconds", () => {
  it("shows seconds with one decimal, French comma", () => {
    expect(formatSeconds(6292)).toBe("6,3 s");
    expect(formatSeconds(4000)).toBe("4 s");
  });
});

describe("timingLines", () => {
  it("says the start is not over while the Worker has reported nothing", () => {
    expect(timingLines(null, null)).toEqual([["Démarrage", "pas terminé"]]);
  });

  it("lists the steps in order, the retries and the time since the page opened", () => {
    const timings = { backend: 6292, pyodide: 3380, packages: 3775, files: 3870, check: 3900, retries: 2 };
    expect(timingLines(timings, 6800)).toEqual([
      ["Pyodide chargé", "3,4 s"],
      ["Paquets installés", "3,8 s"],
      ["Fichiers du backend copiés", "3,9 s"],
      ["Base vérifiée", "3,9 s"],
      ["Backend prêt", "6,3 s"],
      ["Téléchargements relancés", "2"],
      ["Prêt après l'ouverture de la page", "6,8 s"],
    ]);
  });

  it("counts no retry when the Worker reports none", () => {
    expect(timingLines({ backend: 5000 }, null)).toEqual([
      ["Backend prêt", "5 s"],
      ["Téléchargements relancés", "0"],
    ]);
  });
});

describe("serviceWorkerLines", () => {
  const base = {
    supported: true as const,
    disabled: false,
    active: true,
    installing: false,
    waiting: false,
    controlling: true,
    caches: [{ name: "compta-1a2b3c", files: 175 }],
    lastError: null,
  };

  it("says when the browser has no service worker", () => {
    expect(serviceWorkerLines({ supported: false })).toEqual([["Service worker", "non pris en charge par ce navigateur"]]);
  });

  it("shows an active worker with its cache", () => {
    expect(serviceWorkerLines(base)).toEqual([
      ["Service worker", "actif"],
      ["Répond à cette page", "oui"],
      ["Cache", "compta-1a2b3c : 175 fichiers"],
      ["Dernière erreur", "aucune"],
    ]);
  });

  it("tells a waiting update, a removed worker and an install in progress apart", () => {
    const status = (changes: object) => serviceWorkerLines({ ...base, ...changes })[0][1];
    expect(status({ waiting: true })).toBe("actif, une nouvelle version attend la prochaine ouverture");
    expect(status({ disabled: true, active: false })).toBe("retiré à la main");
    expect(status({ active: false, installing: true })).toBe("installation en cours");
    expect(status({ active: false })).toBe("aucun");
  });

  it("shows no cache and the last error", () => {
    expect(serviceWorkerLines({ ...base, caches: [], lastError: "échec" }).slice(2)).toEqual([
      ["Cache", "aucun"],
      ["Dernière erreur", "échec"],
    ]);
  });
});

describe("reportText", () => {
  it("gives a plain text with the date, one block per section", () => {
    const text = reportText("3 décembre 2026 à 14:05", [
      { title: "Système", lines: [["Fenêtre", "1194 x 834"]] },
      {
        title: "Stockage",
        lines: [
          ["Utilisé", "128 Ko"],
          ["Persistant", "non"],
        ],
      },
    ]);
    expect(text).toBe(
      "Diagnostic compta-maison - 3 décembre 2026 à 14:05\n\n" +
        "Système\n  Fenêtre : 1194 x 834\n\n" +
        "Stockage\n  Utilisé : 128 Ko\n  Persistant : non\n",
    );
  });
});
