'use strict'
/* What the product is and whose work it contains. The attribution is required by the license. */
globalThis.Piarun ??= {}
{
    const {element} = Piarun

    const link = (name, href) => element('a', {href}, name)
    const LICENSES = 'inc-scoutsuite/licenses'

    const about = () => [
        element('p', {}, 'Piarun Cloud Security reads the configuration of a cloud account and reports risk areas for manual review.',
            ' Use the sidebar to open a service.'),
        element('p', {}, 'Source code, documentation and issues: ',
            link('romanoff5/piarun-cloud-security', 'https://github.com/romanoff5/piarun-cloud-security'), '.'),
        element('h3', {}, 'Attribution and license'),
        element('p', {}, 'This is a modified version of ', link('Scout Suite', 'https://github.com/nccgroup/ScoutSuite'),
            ', copyright NCC Group and the Scout Suite contributors. The project is independent; NCC Group does not maintain or endorse it.',
            ' Both are free software under the GNU General Public License, version 2, without any warranty. This report contains the ',
            link('license', `${LICENSES}/GPL-2.0.txt`), ' and the ', link('notices of bundled software', `${LICENSES}/NOTICE.txt`), '.')]

    Object.assign(Piarun, {about})
}
