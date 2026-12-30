/* Formatting in the rationale and remediation of a rule.
 *
 * A ruleset can come from anybody, so its texts are untrusted. Only the pieces that KNOWN names are kept, and none of them
 * can hold an attribute. Everything between them is escaped. Never build this the other way round, by removing what is bad.
 */
(function () {
    'use strict'

    const KNOWN = /(<\/?(?:code|samp|b|ul|ol|li)>|<\/?br ?\/?>|&(?:lt|gt|amp);)/

    /** The closing tags down to the named one, or the escaped tag if it was never opened. */
    function closed (open, name) {
        const from = open.lastIndexOf(name)
        if (from < 0) return Handlebars.escapeExpression('</' + name + '>')
        return open.splice(from).reverse().map(inner => '</' + inner + '>').join('')
    }

    function formatted (piece, open) {
        if (piece.startsWith('&')) return piece
        const name = piece.replace(/[^a-z]/g, '')
        if (name === 'br') return '<br>'
        if (piece.startsWith('</')) return closed(open, name)
        open.push(name)
        return piece
    }

    Handlebars.registerHelper('rule_text', function (text) {
        const open = []
        // split() with a group gives the text between two pieces at even places, and the pieces at odd ones.
        const parts = (text === undefined || text === null ? '' : String(text)).split(KNOWN)
            .map((part, place) => place % 2 ? formatted(part, open) : Handlebars.escapeExpression(part))
        return new Handlebars.SafeString(parts.join('') + open.reverse().map(name => '</' + name + '>').join(''))
    })
})()
