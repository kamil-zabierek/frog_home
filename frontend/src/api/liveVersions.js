/**
 * Numery wersji danych z serwera (SSE i nagłówek X-Live-Version).
 *
 * Każda zmiana danych na serwerze dostaje kolejny numer. Karta zapamiętuje numery
 * swoich zmian; gdy zdarzenie SSE niesie tylko je, nie trzeba nic odświeżać
 * (dane po własnej zmianie i tak już pobrano).
 */
export class LiveVersions {
  #own = new Set();
  #seen = null;

  /** Ta karta wykonała zmianę o numerze `version`. */
  markOwn(version) {
    this.#own.add(version);
  }

  /** Nowe połączenie SSE: serwer podaje bieżącą wersję (po restarcie numeracja zaczyna się od nowa). */
  reset(version) {
    this.#own.clear();
    this.#seen = version;
  }

  /**
   * Zdarzenie „change” z wersją `version` (kilka szybkich zmian przychodzi jako jedna, najnowsza).
   * Zwraca true, gdy wśród zmian od ostatnio widzianej jest choć jedna cudza.
   */
  consume(version) {
    const from = this.#seen ?? version - 1;
    let foreign = this.#seen === null || version <= from;
    for (let v = from + 1; v <= version && !foreign; v++) {
      if (!this.#own.has(v)) foreign = true;
    }
    this.#seen = Math.max(version, this.#seen ?? version);
    for (const v of this.#own) if (v <= this.#seen) this.#own.delete(v);
    return foreign;
  }
}

export const liveVersions = new LiveVersions();
