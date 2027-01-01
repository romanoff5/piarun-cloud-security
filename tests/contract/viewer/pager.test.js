'use strict'
const assert = require('node:assert/strict')
const {test} = require('node:test')
const {document, textOf} = require('./fake_document.js')
const {load, plain} = require('./load.js')

const {isLong, pageOf, pager, pageWith, searchText} = load(['dom', 'pager'], {document})
const numbers = count => Array.from({length: count}, (_, number) => number)

test('the pages of a list have every item once and in order', () => {
    for (const count of [0, 1, 99, 100, 101, 250, 1000]) {
        const items = numbers(count), found = []
        for (let page = 0; page < Math.max(1, Math.ceil(count / 100)); page++) found.push(...pageOf(items, page).items)
        assert.deepEqual(plain(found), items)
        assert.equal(isLong(items), count > 100)
    }
    assert.deepEqual(plain(pageOf(numbers(250), 2)), {page: 2, start: 200, total: 250, items: numbers(250).slice(200)})
})

test('a page that does not exist is the first or the last one', () => {
    assert.equal(pageOf(numbers(250), 99).page, 2)
    assert.equal(pageOf(numbers(250), -1).page, 0)
    assert.deepEqual(plain(pageOf([], 5)), {page: 0, start: 0, total: 0, items: []})
    assert.deepEqual([0, 99, 100, 249].map(item => pageWith(numbers(250), item)), [0, 0, 1, 2])
    assert.equal(pageWith(numbers(250), 'gone'), 0)
})

test('a search looks at names and at every value, at any depth', () => {
    const text = searchText('Key', ['eu-west-1'], {Name: 'A "b"', deep: [{x: [0, false, null]}], none: undefined})
    for (const part of ['key', 'eu-west-1', 'name', 'a "b"', 'deep', '0', 'false', 'null']) assert.ok(text.includes(part), part)
    assert.ok(!text.includes('undefined'))
    let nested = 'end'
    for (let depth = 0; depth < 20000; depth++) nested = [nested]
    assert.equal(searchText(nested), 'end')  // Positions in a list are no text.
})

test('the controls say what is open and where they lead', () => {
    const asked = [], {box, show} = pager('things', number => asked.push(number)), [status, ...buttons] = box.children
    const state = () => buttons.map(button => button.disabled)
    const press = () => buttons.forEach(button => button.listeners.click())
    for (const [count, page, text, disabled, targets] of [
        [1250, 0, '1–100 of 1,250', [true, true, false, false], [0, -1, 1, 12]], [1250, 5, '501–600 of 1,250', [false, false, false, false], [0, 4, 6, 12]],
        [1250, 12, '1,201–1,250 of 1,250', [false, false, true, true], [0, 11, 13, 12]], [0, 0, '0 of 0', [true, true, true, true], [0, -1, 1, 0]]]) {
        show(pageOf(numbers(count), page))
        assert.equal(status.textContent, text)
        assert.deepEqual(state(), disabled)
        press()
        assert.deepEqual(asked.splice(0), targets)
    }
    assert.deepEqual(buttons.map(textOf), ['First', 'Previous', 'Next', 'Last'])
    assert.equal(buttons[2].attributes['aria-label'], 'Next page of things')
})
