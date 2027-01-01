'use strict'
/* What a page needs of other resources: names behind IDs, and values of the whole scan. A results file has them. The report server
 * is asked for them, and only if the page needs them. */
globalThis.Piarun ??= {}
{
    const {ask, below, inTurn, isMissing, partPath, valueAt} = Piarun

    const everyField = fields => (fields ?? []).flatMap(field => [field, ...everyField(field.fields)])
    const fieldsOf = ({sections}) => sections.flatMap(({fields}) => everyField(fields))

    /** Every path once, as a list of names. */
    const once = paths => [...new Map(paths.map(path => [path.join('.'), path])).values()]

    /** The type that the IDs of a field are of, if the page needs their names or other fields. */
    const typeOfIds = ({kind, type, link, name, id}) => link ?? (['link', 'named'].includes(kind) && !name && !id ? type : undefined)

    /** [field, whether its path is one of the resource] for the fields and the parts of lines, at every depth. */
    const withParts = (fields, outside = true) => (fields ?? []).flatMap(field => [[field, outside], ...withParts(
        field.parts, outside && field.kind !== 'each'), ...withParts(field.fields, outside && field.kind !== 'each')])

    /** The lists of holders and of linked resources that the page has to know, and values of the scan. */
    function partsFor(declaration, groups) {
        const resources = groups.flatMap(group => group.resources ?? [])
        const isThere = ({path}) => path === undefined || resources.some(({fields}) => !isMissing(valueAt(fields, path)))
        const fields = declaration.sections.flatMap(section => withParts(section.fields))
        const holders = declaration.sections.filter(({kind}) => kind === 'holders').filter(isThere)
        const types = fields.filter(([field, outside]) => typeOfIds(field) && (!outside || isThere(field))).map(([field]) => typeOfIds(field))
        return once([
            ...holders.flatMap(({type, policies}) => [type.split('.'), policies.split('.')]),
            ...fields.filter(([{kind}]) => kind === 'scan').map(([{path}]) => path.split('.')),
            ...types.flatMap(type => groups.map(({places}) => partPath(type, places.map(([, name]) => name)))).filter(path => !path.includes('id'))])
    }

    /** The resources that the places of a page are, such as its VPCs. */
    function homePaths(declaration, groups) {
        const homes = fieldsOf(declaration).filter(({kind}) => kind === 'home')
        return once(homes.flatMap(({path, type}) => groups.filter(({resources}) => resources?.length).map(({places}) =>
            [...partPath(type, places.map(([, name]) => name)), new Map(places).get(path)])))
    }

    const withPart = (node, [name, ...rest], value) => ({...node, [name]: rest.length ? withPart(below(node, name), rest, value) : value})

    /** {results: with the parts that the page needs, homes: {path of a place: its name}}. A part that is too large for the server
     *  stays away, and its IDs have no names. */
    async function withOthers(results, declaration, groups, stored) {
        const homes = homePaths(declaration, groups), nameOf = home => [...home, 'name']
        if (stored !== 'db') return {results, homes: new Map(homes.map(home => [home.join('.'), nameOf(home).reduce(below, results)]))}
        const paths = partsFor(declaration, groups)
        const parts = await inTurn(paths, path => ask('full', path, true))
        const names = await inTurn(homes, home => ask('full', nameOf(home), true))
        return {
            results: paths.reduce((all, path, number) => parts[number].data === undefined ? all : withPart(all, path, parts[number].data), results),
            homes: new Map(homes.map((home, number) => [home.join('.'), names[number].data]))}
    }

    Object.assign(Piarun, {withOthers})
}
