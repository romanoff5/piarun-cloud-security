'use strict'
/* The CSV and JSON files of a finding: a row for each flagged item with its path and all fields of the resource that it belongs to. */
globalThis.Piarun ??= {}
{
    const {list, record} = Piarun.findingData

    /** Why a row has no fields. An item that never had a resource, such as a Region where something is missing, needs no reason. */
    function missing({resource, error, ambiguous}) {
        if (resource !== undefined) return []
        if (error) return [['Not read', `The resource could not be read: ${error.message}`]]
        return ambiguous ? [['Not read', 'More than one resource fits this item.']] : []
    }

    function rowOf({path, value}, match) {
        const {places = [], fields} = match.resource ?? {}
        return {path, places: new Map([['Item', path ?? value], ...places, ...missing(match)]),
            fields: record(fields) ? fields : fields === undefined ? {} : {Value: fields}}
    }

    /** A function that makes the file in a format, or undefined if nothing is flagged. groups: of findingResourceGroups(). */
    function findingFile(rule, rows, groups) {
        const matches = new Map([...groups.values()].flatMap(list).map(({row, match}) => [row, match]))
        const flagged = rows.filter(({kind}) => kind === 'flagged')
        return flagged.length ? format => Piarun.tableFile(rule, flagged.map(row => rowOf(row, matches.get(row) ?? {})), format) : undefined
    }

    Object.assign(Piarun.findingData, {findingFile})
}
