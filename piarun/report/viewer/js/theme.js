'use strict'
/* Dark or light, and the account in the header of every page. The theme is kept in the browser, the account switch is not. */
globalThis.Piarun ??= {}
{
    const KEY = 'dark_theme_enabled'
    const listeners = []

    function stored() {
        try {
            return localStorage.getItem(KEY)
        } catch {
            return null  // The reader has blocked the storage of the browser.
        }
    }

    const isDark = () => document.documentElement.dataset.theme !== 'light'

    function show(dark) {
        document.documentElement.dataset.theme = dark ? 'dark' : 'light'
        for (const listener of listeners) listener(dark)
    }

    function setDark(dark) {
        show(dark)
        try {
            localStorage.setItem(KEY, String(dark))
        } catch {
            // The choice then holds until the page is closed.
        }
    }

    show(stored() !== 'false')  // Before the page is drawn, so that it does not change its colour.

    Object.assign(Piarun, {isDark, setDark, onTheme: listener => listeners.push(listener)})
}
