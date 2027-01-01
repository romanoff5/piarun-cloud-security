/* Report shell behaviour: sidebar disclosure, current page and breadcrumb.
 * Text from the report is only ever set with textContent. The page uses location.hash
 * as its router, so nothing here may link to an ordinary #anchor.
 */
(function (scope) {
    'use strict'

    const byId = id => document.getElementById(id)

    function setExpanded(toggle, open) {
        if (toggle) toggle.setAttribute('aria-expanded', String(open))
    }

    /** Mark the link of the open page, open the groups around it and update the breadcrumb.
     * home: the link of the dashboard. titleOf: gives the name that a service or group is shown with. */
    function syncNavigation(path, home, titleOf) {
        const nav = byId('nav-scroll')
        if (!nav) return
        for (const link of nav.querySelectorAll('.nav-current, [aria-current]')) {
            link.classList.remove('nav-current')
            link.removeAttribute('aria-current')
        }
        const parts = path.split('.')
        const dashboard = parts[0] === 'services' && parts[1] ? '#services.' + parts[1] + '.findings' : ''
        const links = Array.from(nav.querySelectorAll('a[href]'))
        const exact = links.find(link => link.getAttribute('href') === '#' + path)
        const current = path === '' ? home
            : exact || (dashboard && links.find(link => link.getAttribute('href') === dashboard))
        if (current) {
            if (path !== '') current.classList.add('nav-current')
            current.setAttribute('aria-current', exact || path === '' ? 'page' : 'true')
            for (let list = current.closest('ul'); list && nav.contains(list); list = list.parentElement.closest('ul')) {
                const toggle = list.previousElementSibling
                if (toggle && toggle.classList.contains('nav-toggle')) setExpanded(toggle, true)
            }
            current.scrollIntoView({block: 'nearest'})
        }
        setExpanded(byId('nav-menu-toggle'), false)
        updateBreadcrumb(path, parts, dashboard, titleOf)
    }

    function updateBreadcrumb(path, parts, dashboard, titleOf) {
        const crumb = byId('report-breadcrumb')
        crumb.textContent = ''
        crumb.hidden = path === ''
        if (path === '') return
        const add = (text, href) => {
            if (crumb.childNodes.length) {
                const separator = document.createElement('span')
                separator.setAttribute('aria-hidden', 'true')
                separator.textContent = '/'
                crumb.append(separator)
            }
            const item = document.createElement(href ? 'a' : 'span')
            if (href) item.setAttribute('href', href)
            item.textContent = text
            crumb.append(item)
        }
        add('Dashboard', '#')
        const name = parts[0] === 'service_groups' || parts[0] === 'services' ? parts[1] : ''
        if (name) add(titleOf(name), dashboard && dashboard !== '#' + path ? dashboard : '')
    }

    document.addEventListener('click', event => {
        const target = event.target.closest ? event.target : null
        if (!target) return
        const toggle = target.closest('.nav-toggle, #nav-menu-toggle')
        if (toggle) {
            setExpanded(toggle, toggle.getAttribute('aria-expanded') !== 'true')
        } else if (target.closest('.menu-setting')) {
            event.stopPropagation() // Keep the settings menu open while a switch is used.
        }
    })

    scope.syncNavigation = syncNavigation
})(window)
