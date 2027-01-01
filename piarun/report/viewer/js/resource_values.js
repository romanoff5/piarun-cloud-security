'use strict'
/* How a value of a resource looks. Nothing that is missing may look like an answer of the cloud, and no two of these look the
 * same: not read, not in the results, no value (null), empty, false, 0. Values are only ever text.
 */
globalThis.Piarun ??= {}
{
    const {addressOf, below, element, isObject, partPath} = Piarun

    /** Something that the viewer says about a value, in another look than the value itself. */
    const note = (text, look = 'missing') => element('span', {class: `value-note value-${look}`}, text)
    const unread = () => note('Not read', 'unread')

    const valueAt = (fields, path) => path.split('.').reduce(below, fields)
    const isMissing = value => value === undefined || value === null
    const isEmpty = value => isMissing(value) || value === '' || (typeof value === 'object' && Object.keys(value).length === 0)

    /** The words for a value without content, or null if it has some. */
    function emptyWords(value) {
        if (value === undefined) return 'Not in the results'
        if (value === null) return 'None'
        if (typeof value === 'string') return value.trim() === '' ? (value === '' ? '(empty)' : '(only spaces)') : null
        return isEmpty(value) ? (Array.isArray(value) ? '(empty list)' : '(empty)') : null
    }

    /** A value as text. One with parts, where the declaration expects none, is shown with all of them. */
    function shownValue(value, tag = 'span') {
        const words = emptyWords(value)
        if (words !== null) return note(words)
        if (typeof value === 'object') return element('code', {class: 'value'}, JSON.stringify(value))
        return element(tag, {class: 'value'}, String(value))
    }

    /** Whether the scan could not read a field. rules: "unread" of a declaration. A value that is there is no gap. */
    function isUnread(fields, path, rules) {
        return rules.some(rule => {
            if (!rule.fields.includes(path)) return false
            if (rule.status) return !isMissing(valueAt(fields, rule.status)) && valueAt(fields, rule.status) !== 'complete'
            if (rule.names) return Array.isArray(valueAt(fields, rule.names)) && valueAt(fields, rule.names).includes(path)
            return valueAt(fields, path) === null
        })
    }

    /** AWS writes some of its switches as text. */
    const asSwitch = value => value === true || value === 'true' ? true : value === false || value === 'false' ? false : null

    function choice({yes, no}, value) {
        const on = asSwitch(value)
        if (on !== null) return element('span', {class: 'value'}, on ? yes : no)
        return value === null ? note('Unknown') : shownValue(value)
    }

    /** The name of the resource behind an ID. It is unknown with the results in a database, because the page did not load it. */
    function link({type}, value, {places}, results) {
        if (isEmpty(value) || typeof value === 'object') return shownValue(value)
        const list = partPath(type, places.values()), target = list.reduce(below, results)
        const found = below(target, String(value))
        if (target !== undefined && found === undefined) return shownValue(value, 'samp')
        const name = found?.name
        return element('a', {class: 'value', href: addressOf([...list, String(value), 'view'])}, element(
            'samp', {}, isEmpty(name) || isObject(name) ? String(value) : String(name)))
    }

    /** {kind of a field: element for its value}. Only "place" is not about a value. */
    const KINDS = {
        text: (field, value) => shownValue(value),
        code: (field, value) => shownValue(value, 'samp'),
        choice,
        present: ({yes, no}, value) => element('span', {class: 'value'}, isEmpty(value) || value === false ? no : yes),
        place: ({path}, value, {places}) => shownValue(places.get(path)),
        link,
    }

    /** fields: the object that has the value, which can be a part of the resource. */
    function fieldValue(field, fields, resource, {rules, results}) {
        const value = field.kind === 'place' ? undefined : valueAt(fields, field.path)
        if (isEmpty(value) && isUnread(fields, field.path, rules)) return unread()
        return KINDS[field.kind](field, value, resource, results)
    }

    /** Whether the page says the whole value of a field, and not only whether there is one. */
    const saysAll = ({kind}) => !['present', 'place', 'link'].includes(kind)

    Object.assign(Piarun, {fieldValue, isEmpty, isMissing, isUnread, note, saysAll, shownValue, unread, valueAt})
}
