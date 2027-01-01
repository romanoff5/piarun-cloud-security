/* What today's page needs beside navigation.js. First its own elements and its settings, then its dialogs. */
(function (scope) {
    'use strict'

    const byId = id => document.getElementById(id)
    const sync = scope.syncNavigation
    scope.syncNavigation = path => sync(path, byId('scoutsuite_navbar'), scope.makeTitle)

    document.addEventListener('click', event => {
        if (!event.target.closest || !event.target.closest('#skip-to-content')) return
        event.preventDefault()
        byId('section_title-h2').focus()
    })

    document.addEventListener('change', event => {
        if (event.target.id !== 'scout_display_account_id_on_all_pages') return
        const onDashboard = window.location.hash.length < 2
        byId('account_id.details').style.display = event.target.checked || onDashboard ? '' : 'none'
    })
})(window);

(function (scope) {
    'use strict'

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
})(window)
