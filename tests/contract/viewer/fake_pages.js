'use strict'
/* Small pages that keep to the contract in piarun/report/viewer/js/pages.js, in place of the old ones.
 * The types of ELBV2: Lbs, Listeners and lists of items can be read and saved, Listeners is slow, Regions fails, DNS domains is empty.
 */
globalThis.Piarun ??= {}
globalThis.calls = []
{
    const wait = milliseconds => new Promise(done => setTimeout(done, milliseconds))

    async function show(path, element) {
        calls.push(['show', path, element.isConnected && element.childNodes.length === 0, typeof runResults])
        if (path.endsWith('.regions')) throw new Error('No regions <b>today</b>')
        if (path.endsWith('.nosuch')) throw new Error('Nothing here')
        if (path.endsWith('.dns_domains')) return undefined
        if (path.endsWith('.listeners')) await wait(400)
        element.append(`Page of ${path}`)
        const filter = document.createElement('input')
        filter.setAttribute('aria-label', 'Name')
        return /\.(lbs|listeners|items)$/.test(path) ? {savable: true, filters: [filter]} : {}
    }

    Piarun.pages = {
        show,
        leave: () => calls.push(['leave']),
        save: (path, format) => {
            calls.push(['save', path, format])
            if (format === 'json') throw new Error('The disk is full')
        },
        theme: dark => calls.push(['theme', dark]),
    }
}
