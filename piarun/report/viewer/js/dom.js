'use strict'
/* Elements of the page. A value of the report only ever becomes text or the value of a harmless attribute, never markup. */
globalThis.Piarun ??= {}
{
    const ATTRIBUTES = new Set(['class', 'id', 'type', 'title', 'hidden', 'role', 'scope', 'colspan', 'tabindex', 'for'])
    const ADDRESS = /^(#|https:\/\/|inc-[a-z]+\/)/  // A page of the report, a server with TLS, a file of the report.

    function permitted(name, value) {
        if (name === 'href') return ADDRESS.test(value)
        return ATTRIBUTES.has(name) || name.startsWith('aria-') || name.startsWith('data-')
    }

    /** A new element. children: elements and texts; null and undefined are left out. */
    function element(tag, attributes = {}, ...children) {
        const made = document.createElement(tag)
        for (const [name, value] of Object.entries(attributes)) {
            if (!permitted(name, String(value))) throw new Error(`${name} is not permitted here`)
            made.setAttribute(name, value)
        }
        made.append(...children.flat().filter(child => child !== null && child !== undefined))
        return made
    }

    const icon = name => element('span', {class: `ui-icon ui-icon-${name}`, 'aria-hidden': 'true'})

    const byId = id => document.getElementById(id)

    Object.assign(Piarun, {element, icon, byId})
}
