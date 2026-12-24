/* Compile every report template with the bundled Handlebars and check its references.
 *
 * usage: node verify_report_templates.js <handlebars.min.js> <output/data directory>
 *
 * A template that does not parse, or that names a missing partial or helper, only
 * fails when a reviewer opens that page. Handlebars 4 also counts a parent level
 * ("../") only for blocks that change the context, so a surplus "../" prints nothing
 * instead of failing. All three are reported here, for every provider.
 */
'use strict';
const fs = require('fs');
const path = require('path');

const Handlebars = require(path.resolve(process.argv[2]));
const data = path.resolve(process.argv[3]);
const html = path.join(data, 'html');

// Blocks whose helper renders with the caller's own context.
const SAME_CONTEXT = new Set(['if', 'unless', 'ifEqual', 'unlessEqual', 'ifLooseEqual', 'ifPositive', 'ifShow',
    'greaterThan', 'greaterLengthThan', 'ifHasProfiles', 'hasKeys']);
// Known, pre-existing defects in unused or deferred-provider templates. Do not add new entries.
const KNOWN = new Set([
    'singles.html partial redshift_cluster',
    'services.ecs.regions.id.instances.html partial services.ecs.regions.id.instance',
    'services.rds.regions.id.instances.html partial services.rds.regions.id.instance',
    'services.securitycenter.subscriptions.id.auto_provisioning_settings.html partial modal_template',
    'services.securitycenter.subscriptions.id.pricings.html partial modal_template',
    'services.securitycenter.subscriptions.id.security_contacts.html partial modal_template',
    'services.securitycenter.subscriptions.id.settings.html partial modal_template',
    'services.rbac.subscriptions.id.roles.html parent ../resource_type',
    'services.rbac.subscriptions.id.roles.html parent ../resource_id',
    'services.iam.projects.id.bindings.html parent ../resource_type',
    'services.iam.projects.id.bindings.html parent ../resource_id'
]);

const list = directory => fs.existsSync(directory)
    ? fs.readdirSync(directory).filter(name => name.endsWith('.html')).sort().map(name => path.join(directory, name)) : [];
const read = file => fs.readFileSync(file, 'utf8');
const templates = text => [...text.matchAll(
    /<script\b[^>]*?type="text\/x-handlebars-template"[^>]*>([\s\S]*?)<\/script>/g)].map(match => match[1]);
const names = (text, method) => [...text.matchAll(new RegExp(method + '\\(\\s*["\']([^"\']+)["\']', 'g'))].map(m => m[1]);

const scripts = list(html).map(read).concat(fs.readdirSync(path.join(data, 'inc-scoutsuite'))
    .filter(name => name.endsWith('.js')).map(name => read(path.join(data, 'inc-scoutsuite', name))));
const providers = fs.readdirSync(path.join(html, 'partials'), {withFileTypes: true})
    .filter(entry => entry.isDirectory()).map(entry => entry.name);
const problems = new Set();
let compiled = 0;

function inspect(file, source, partials, helpers) {
    const report = message => {
        if (!KNOWN.has(path.basename(file) + ' ' + message)) problems.add(path.relative(html, file) + ': ' + message);
    };
    let ast;
    try {
        ast = Handlebars.parse(source);
        Handlebars.precompile(source);
    } catch (error) {
        report(error.message);
        return;
    }
    const expression = (node, depth) => {
        if (node.type === 'SubExpression') call(node, depth, true);
        else if (node.type === 'PathExpression' && !node.data && node.depth > depth) report('parent ' + node.original);
    };
    const call = (node, depth, isHelper) => {
        const target = node.path || node.name;
        if (node.type === 'PartialStatement') {
            if (target.type === 'PathExpression' && !partials.has(target.original)) report('partial ' + target.original);
            if (target.type === 'SubExpression') call(target, depth, true);
        } else {
            if (isHelper && !helpers.has(target.original)) report('helper ' + target.original);
            expression(target, depth);
        }
        node.params.forEach(parameter => expression(parameter, depth));
        if (node.hash) node.hash.pairs.forEach(pair => expression(pair.value, depth));
    };
    const walk = (program, depth) => program && program.body.forEach(node => {
        if (node.type === 'MustacheStatement' || node.type === 'PartialStatement') {
            call(node, depth, node.type === 'MustacheStatement' && node.params.length > 0);
        } else if (node.type === 'BlockStatement') {
            const helper = node.path.original;
            call(node, depth, node.params.length > 0);
            walk(node.program, depth + (SAME_CONTEXT.has(helper) ? 0 : 1));
            walk(node.inverse, depth + (helper === 'ifType' ? 1 : 0));
        }
    });
    walk(ast, 0);
    compiled++;
}

for (const provider of providers) {
    const files = ['partials', 'partials/' + provider, 'summaries', 'summaries/' + provider, 'conditionals']
        .flatMap(directory => list(path.join(html, directory)));
    const texts = files.map(read);
    const partials = new Set(texts.flatMap(text => names(text, 'registerPartial')));
    const helpers = new Set(Object.keys(Handlebars.helpers).concat(
        scripts.concat(texts).flatMap(text => names(text, 'registerHelper'))));
    files.forEach((file, index) => templates(texts[index]).forEach(source => inspect(file, source, partials, helpers)));
}
if (!compiled || providers.length < 7) problems.add('Template discovery is incomplete');
if (problems.size) {
    console.error([...problems].sort().join('\n'));
    process.exit(1);
}
console.log('Report templates compile with Handlebars ' + Handlebars.VERSION + ': ' + compiled + ' checks');
