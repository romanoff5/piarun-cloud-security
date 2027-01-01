'use strict'
/* The sections of a resource: lists of fields, documents, groups, and "All fields" with everything that the others leave out. */
globalThis.Piarun ??= {}
{
    const {element, fieldLines, fieldValue, holderRows, isEmpty, isMissing, isObject, isShown, isTable, isUnread, labelled, note, shownPaths,
        shownValue, table, unread, valueAt} = Piarun

    const title = (text, ...more) => element('h4', {class: 'resource-heading'}, text, ...more)
    const badge = text => element('span', {class: 'badge'}, text)
    const section = (...content) => element('section', {class: 'resource-section'}, ...content)

    /** A part that a reader opens. Its content is made then, because there can be thousands of them on a page. */
    function closedSection(text, makeContent) {
        const part = element('details', {class: 'resource-section'}, element('summary', {}, title(text, badge('Details'))))
        part.addEventListener('toggle', () => part.open && part.childElementCount === 1 && part.append(makeContent()))
        return part
    }

    /** How many there are. Nothing if the results do not say it; the lines below have the word for that. */
    function counted(path, {fields}, {rules}) {
        const value = path === undefined ? undefined : valueAt(fields, path)
        if (path !== undefined && isEmpty(value) && isUnread(fields, path, rules)) return unread()
        return isMissing(value) ? null : badge(String(typeof value === 'object' ? Object.keys(value).length : value))
    }

    /** Nothing if all lines depend on something that the resource does not have, unless the heading has a number. */
    function fieldList({title: text, count, fields}, resource, context) {
        const lines = fieldLines(fields, resource.fields, resource, context), number = counted(count, resource, context)
        if (!lines.length && number === null) return null
        return section(text === undefined ? null : title(text, number), element('ul', {class: 'resource-fields'}, ...lines))
    }

    /** A table, or the value itself if it has no rows or another form than the declaration expects. */
    function tablePart({title: text, path, columns}, resource, context) {
        const value = valueAt(resource.fields, path)
        return section(title(text), isTable(value) ? table(columns.map(({label}) => label), Object.entries(value).map(([name, entry]) =>
            columns.map(column => column.kind === 'name' ? shownValue(name) : fieldValue(column, entry, resource, {...context, rules: []}))))
            : element('p', {class: 'resource-empty'}, fieldValue({kind: 'text', path}, resource.fields, resource, context)))
    }

    function holders(part, resource, context) {
        const value = valueAt(resource.fields, part.path)
        return section(title(part.title), isTable(value) ? table([`${part.label} name`, 'Policy name', 'Condition?'], holderRows(part, value, resource, context))
            : element('p', {class: 'resource-empty'}, fieldValue({kind: 'text', path: part.path}, resource.fields, resource, context)))
    }

    function documentPart({title: text, path, optional}, {fields}, {rules}) {
        const value = valueAt(fields, path)
        if (!isEmpty(value)) return closedSection(text, () => element('pre', {}, JSON.stringify(value, null, 2)))
        if (isUnread(fields, path, rules)) return section(title(text, unread()))
        return optional && isMissing(value) ? null : section(title(text), element('p', {class: 'resource-empty'}, shownValue(value)))
    }

    /** The path of a number beside a heading. Of anything else the heading only says how much it has. */
    const numberPath = (path, fields) => path !== undefined && typeof valueAt(fields, path) === 'number' ? [path.split('.')] : []

    const isGrouped = value => isObject(value) && Object.values(value).every(list => Array.isArray(list) && list.every(isObject))

    function groupList(value, fields, resource, context) {
        return element('ul', {}, ...Object.entries(value).map(([name, entries]) => element('li', {}, name, ...entries.map(entry => element(
            'ul', {}, ...fields.map(field => element('li', {}, ...labelled(field.label, fieldValue(field, entry, resource, context)))))))))
    }

    function groups({title: text, path, count, fields}, resource, context) {
        const value = valueAt(resource.fields, path), number = valueAt(resource.fields, count)
        const gap = isUnread(resource.fields, path, context.rules)
        const shownCount = isMissing(number) && gap ? unread() : badge(typeof number === 'number' ? String(number) : shownValue(number))
        return section(title(text, shownCount), isGrouped(value) ? groupList(value, fields, resource, context)
            : isMissing(value) ? null : tree(value), gap && !isMissing(number) ? note('Not read completely', 'unread') : null)
    }

    /** Every value below an object under its own name. empty: gives the element for a field without content. */
    function tree(value, empty = (path, content) => shownValue(content), path = []) {
        return element('ul', {class: 'resource-tree'}, ...Object.entries(value).map(([name, content]) => {
            const here = [...path, name]
            if (isEmpty(content)) return element('li', {}, ...labelled(name, empty(here.join('.'), content)))
            return typeof content === 'object' ? element('li', {}, `${name}:`, tree(content, empty, here))
                : element('li', {}, ...labelled(name, shownValue(content)))
        }))
    }

    const treeOf = (fields, value, rules) => tree(value, (path, content) =>
        isUnread(fields, path, rules) ? unread() : shownValue(content))

    function treePart({title: text, path}, {fields}, {rules}) {
        const value = valueAt(fields, path)
        return section(title(text), isEmpty(value) ? element('p', {class: 'resource-empty'}, isUnread(fields, path, rules) ? unread()
            : shownValue(value)) : treeOf(fields, value, rules))
    }

    const SECTIONS = {
        fields: fieldList, document: documentPart, groups, table: tablePart, holders,
        tree: treePart,
    }

    /** The paths that a section shows completely, as lists of names. "*" is any name. */
    const SHOWN = {
        fields: ({count, fields}, resource) => [
            ...numberPath(count, resource), ...fields.flatMap(field => shownPaths(field, resource))],
        document: ({path, optional}, resource) => optional && isMissing(valueAt(resource, path)) ? [] : [path.split('.')],
        groups: ({path, count, fields}, resource) => [...numberPath(count, resource), ...isGrouped(valueAt(resource, path))
            ? fields.map(field => [...path.split('.'), '*', '*', ...field.path.split('.')]) : [path.split('.')]],
        tree: ({path}) => [path === undefined ? [] : path.split('.')],
        table: ({path, columns}, resource) => isTable(valueAt(resource, path))
            ? columns.flatMap(column => column.path ? [[...path.split('.'), '*', ...column.path.split('.')]] : []) : [path.split('.')],
        holders: () => [],  // The table says only whether there is a condition, and not which one.
    }

    /** A value without the parts behind these paths, or undefined if nothing is left. Entries of a list keep their number. */
    function remaining(value, shown) {
        if (shown.some(path => path.length === 0)) return undefined
        if (!shown.length || isEmpty(value) || typeof value !== 'object') return value
        const left = Object.entries(value).map(([name, content]) => [name, remaining(content, shown
            .filter(([first]) => first === name || first === '*').map(path => path.slice(1)))]).filter(([, content]) => content !== undefined)
        return left.length ? Object.fromEntries(left) : undefined
    }

    function allFields({fields}, {name, sections}, {rules}) {
        const left = remaining(fields, [...name === undefined ? [] : [name.split('.')], ...sections.filter(part => isShown(part, fields)).flatMap(part => SHOWN[part.kind](part, fields))])
        if (left === undefined) return element('p', {class: 'resource-empty'}, 'Everything that the results have is shown above.')
        return isObject(left) ? treeOf(fields, left, rules) : shownValue(left)
    }

    /** The sections of a resource in their order, and "All fields" at the end. */
    const resourceSections = (resource, declaration, context) => [
        ...declaration.sections.filter(part => isShown(part, resource.fields)).map(part => SECTIONS[part.kind](part, resource, context)),
        closedSection('All fields', () => allFields(resource, declaration, context))]

    Object.assign(Piarun, {remaining, resourceSections})
}
