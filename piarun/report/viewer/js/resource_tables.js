'use strict'
/* Tables of a resource, and the rows for the users, groups and roles that have an IAM policy for it. */
globalThis.Piarun ??= {}
{
    const {below, element, isEmpty, isMissing, isObject, link, shownValue} = Piarun

    /** Whether every entry of a list or an object can be a row. */
    const isTable = value => !isEmpty(value) && typeof value === 'object' && Object.values(value).every(isObject)

    /** titles: of the columns. rows: lists of elements. */
    const table = (titles, rows) => element('div', {class: 'resource-table'}, element(
        'table', {}, element('thead', {}, element('tr', {}, ...titles.map(title => element('th', {scope: 'col'}, title)))),
        element('tbody', {}, ...rows.map(cells => element('tr', {}, ...cells.map(cell => element('td', {}, cell)))))))

    const INLINE = 'inline_policies'  // They are a part of their holder and have no page of their own.

    /** The name of a policy that is a part of its holder. type: of the holder. */
    function inlineName(type, holder, policy, results) {
        const name = [...type.split('.'), holder, INLINE, policy, 'name'].reduce(below, results)
        return shownValue(typeof name === 'string' && name !== '' ? name : policy)
    }

    /** value: {holder: {policies or inline_policies: {policy: {condition}}}}. A row for each policy of each holder. */
    function holderRows({type, policies}, value, resource, context) {
        const nameOf = (kind, id) => link({type: kind, tag: 'span'}, id, resource, context)
        const names = {policies: (_, policy) => nameOf(policies, policy),
            [INLINE]: (holder, policy) => inlineName(type, holder, policy, context.results)}
        return Object.entries(value).flatMap(([holder, sources]) => Object.entries(names).flatMap(([source, policyName]) =>
            Object.entries(isObject(sources[source]) ? sources[source] : {}).map(([policy, entry]) => [
                nameOf(type, holder), policyName(holder, policy), shownValue(!isMissing(below(entry, 'condition')))])))
    }

    Object.assign(Piarun, {holderRows, isTable, table})
}
