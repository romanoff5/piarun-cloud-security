'use strict'
/* Files that the reader saves. They are made in the browser; nothing is sent. */
globalThis.Piarun ??= {}
{
    // Names of resources are untrusted. A quote in front stops a spreadsheet from running them as a formula.
    const harmless = text => /^[=+\-@\t\r]/.test(text) ? `'${text}` : text

    function field(value) {
        const text = typeof value === 'number' ? String(value) : harmless(String(value ?? ''))
        return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text
    }

    const csv = rows => rows.map(row => `${row.map(field).join(',')}\n`).join('')

    function saveFile(name, text, type) {
        const address = URL.createObjectURL(new Blob([text], {type}))
        const link = document.createElement('a')
        link.href = address
        link.download = name
        document.body.append(link)
        link.click()
        link.remove()
        setTimeout(() => URL.revokeObjectURL(address), 10000)  // The browser still reads it after the click.
    }

    Object.assign(Piarun, {csv, saveFile})
}
