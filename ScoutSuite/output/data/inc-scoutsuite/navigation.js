/* Report shell behaviour: sidebar disclosure, current page, breadcrumb and dialog focus.
 * Text from the report is only ever set with textContent. The page uses location.hash
 * as its router, so nothing here may link to an ordinary #anchor.
 */
(function (scope) {
    'use strict'

    const byId = id => document.getElementById(id)

    function setExpanded(toggle, open) {
        if (toggle) toggle.setAttribute('aria-expanded', String(open))
    }

    /** Mark the link of the open page, open the groups around it and update the breadcrumb. */
    function syncNavigation(path) {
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
        const current = path === '' ? byId('scoutsuite_navbar')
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
        updateBreadcrumb(path, parts, dashboard)
    }

    function updateBreadcrumb(path, parts, dashboard) {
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
        if (name) add(scope.makeTitle(name), dashboard && dashboard !== '#' + path ? dashboard : '')
    }

    document.addEventListener('click', event => {
        const target = event.target.closest ? event.target : null
        if (!target) return
        const toggle = target.closest('.nav-toggle, #nav-menu-toggle')
        if (toggle) {
            setExpanded(toggle, toggle.getAttribute('aria-expanded') !== 'true')
        } else if (target.closest('#skip-to-content')) {
            event.preventDefault()
            byId('section_title-h2').focus()
        } else if (target.closest('.menu-setting')) {
            event.stopPropagation() // Keep the settings menu open while a switch is used.
        }
    })

    document.addEventListener('change', event => {
        if (event.target.id !== 'scout_display_account_id_on_all_pages') return
        const onDashboard = window.location.hash.length < 2
        byId('account_id.details').style.display = event.target.checked || onDashboard ? '' : 'none'
    })

    // Bootstrap moves focus into a dialog but does not name it or give focus back.
    window.addEventListener('DOMContentLoaded', () => {
        let opener = null
        scope.$('#modal-container').on('show.bs.modal', function () {
            opener = document.activeElement
            // The sanitizer's click handler stops the event that would close the menu.
            scope.$('.nav-tools .dropdown.show .dropdown-toggle').dropdown('hide')
            const title = this.querySelector('.modal-title')
            if (title) {
                title.id = title.id || 'modal-title'
                this.setAttribute('aria-labelledby', title.id)
            }
        }).on('hidden.bs.modal', () => {
            const menu = opener && opener.closest('.dropdown')
            const target = menu ? menu.querySelector('.dropdown-toggle') : opener
            if (target && target !== document.body) target.focus()
        })
    })

    scope.syncNavigation = syncNavigation
})(window)
