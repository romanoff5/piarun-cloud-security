'use strict'
/* The scripts of the viewer as a browser reads them: in order, into one global scope. */
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')

const FOLDER = path.join(__dirname, '../../../piarun/report/viewer/js')

/** A scope with these scripts. globals: what a browser would have, for example document. */
function load(names, globals = {}) {
    const scope = vm.createContext({URL, Blob, ...globals})
    for (const name of names) vm.runInContext(fs.readFileSync(path.join(FOLDER, `${name}.js`), 'utf-8'), scope, {filename: name})
    return scope.Piarun
}

/** The same value made here. Objects of another scope have other prototypes, which a strict comparison sees. */
const plain = value => JSON.parse(JSON.stringify(value))

module.exports = {load, plain}
