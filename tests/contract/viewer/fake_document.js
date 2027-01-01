'use strict'
/* As much of a document as the lines of a resource need, so that their text can be read without a browser. */

class Element {
    constructor(tag) { Object.assign(this, {tag, attributes: {}, children: [], listeners: {}, open: false}) }

    setAttribute(name, value) { this.attributes[name] = String(value) }

    addEventListener(name, action) { this.listeners[name] = action }

    append(...children) { this.children.push(...children) }

    get childElementCount() { return this.children.filter(child => child instanceof Element).length }
}

/** The text of an element, with "|" between the entries of a list. Closed parts are opened first. */
function textOf(node) {
    if (!(node instanceof Element)) return String(node)
    if (node.listeners.toggle && !node.open) {
        node.open = true
        node.listeners.toggle()
    }
    return node.children.map(textOf).join(node.tag === 'ul' ? ' | ' : '').replace(/\s+/g, ' ')
}

/** The addresses of all links below an element. */
const linksOf = node => node instanceof Element ? [node.attributes.href ?? [], ...node.children.map(linksOf)].flat() : []

module.exports = {document: {createElement: tag => new Element(tag)}, linksOf, textOf}
