/* The texts of rules in the report: a few plain tags are shown, and everything else stays text.
 *
 * usage: node verify_rule_texts.js <handlebars.min.js> <rule_text.js> <folder with providers> [<another one>]
 */
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');

global.Handlebars = require(path.resolve(process.argv[2]));
require(path.resolve(process.argv[3]));
const providers = process.argv.slice(4).map(folder => path.resolve(folder));
const template = global.Handlebars.compile('{{rule_text text}}');
const shown = text => template({text: text});

const FORMATTED = [
    ['In <code>Principal</code>, use <b>one</b> account.', 'In <code>Principal</code>, use <b>one</b> account.'],
    ['a<br>b<br/>c<br />d</br>e', 'a<br>b<br>c<br>d<br>e'],
    ['<ol><li><samp>x</samp></li></ol><ul><li>y</li></ul>', '<ol><li><samp>x</samp></li></ol><ul><li>y</li></ul>'],
    ['write &lt;name&gt; &amp; go', 'write &lt;name&gt; &amp; go'],
    ['a < b & c', 'a &lt; b &amp; c'],
    ['', ''], [undefined, ''], [null, ''], [7, '7']
];
// A tag that is not closed is closed at the end, and a closing tag without its beginning stays text.
const UNBALANCED = [
    ['<b>a', '<b>a</b>'], ['a</b>', 'a&lt;/b&gt;'], ['<ol><li>a<li>b</li></ol>c', '<ol><li>a<li>b</li></li></ol>c'],
    ['<b><code>a</b>c</code>', '<b><code>a</code></b>c&lt;/code&gt;']
];
const HOSTILE = [
    '<script>alert(1)</script>', '<img src=x onerror=alert(1)>', '<b onclick="alert(1)">x</b>', '<code\nonmouseover=alert(1)>',
    '<B>x</B>', '< b>x', '<b/onclick=alert(1)>', '<br onload=alert(1)>', '<a href="javascript:alert(1)">x</a>',
    '<svg onload=alert(1)>', '<li style="background:url(https://example.invalid)">', '</div><iframe src=x>', '<<b>script>',
    '&lt;script&gt;alert(1)&lt;/script&gt;', '&#60;script&#62;', '"><script>alert(1)</script>', '{{{constructor}}}', '<resourceGroupName>'
];
const TAG = /<\/?(?:code|samp|b|ul|ol|li)>|<br>/g;

for (const [text, expected] of FORMATTED.concat(UNBALANCED)) assert.strictEqual(shown(text), expected, String(text));
for (const text of HOSTILE) {
    const rest = shown(text).replace(TAG, '');
    assert(!/[<>"]/.test(rest), 'markup got through: ' + text + ' -> ' + shown(text));
}
assert.strictEqual(shown('&#60;b&#62;'), '&amp;#60;b&amp;#62;');

/** Whether every tag is closed in the right order. */
function isNested(html) {
    const open = [];
    for (const [tag] of html.matchAll(TAG)) {
        if (tag === '<br>') continue;
        if (!tag.startsWith('</')) open.push(tag);
        else if (open.pop() !== tag.replace('/', '')) return false;
    }
    return open.length === 0;
}

let texts = 0;
for (const place of providers.flatMap(root => fs.readdirSync(root).map(provider => path.join(root, provider)))) {
    const folder = path.join(place, 'rules', 'findings');
    for (const name of fs.existsSync(folder) ? fs.readdirSync(folder).filter(entry => entry.endsWith('.json')) : []) {
        const rule = JSON.parse(fs.readFileSync(path.join(folder, name), 'utf8'));
        for (const text of [rule.rationale, rule.remediation].filter(Boolean)) {
            const html = shown(text);
            const where = path.basename(place) + '/' + name;
            assert(isNested(html), where + ': tags are not nested');
            assert(!/&lt;\/?(code|samp|b|br|ul|ol|li)\s*\/?&gt;/.test(html), where + ': a tag is shown as text');
            texts++;
        }
    }
}
assert(texts > 1100, 'Rule texts are missing: ' + texts);

const dashboard = fs.readFileSync(path.join(path.dirname(process.argv[3]), '..', 'html', 'partials', 'dashboard.html'), 'utf8');
for (const field of ['rationale', 'remediation']) {
    assert(dashboard.includes('<div class="scout-finding-text">{{rule_text ' + field + '}}</div>'), field + ' is not formatted');
}
console.log('Rule texts are shown with their formatting and nothing else: ' + texts + ' texts');
