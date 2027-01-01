'use strict'
/* The pages of resources and findings. A resource type with a declaration is drawn by resource_page.js. All others come from
 * scripts that the browser reads before those of the viewer, which put them into Piarun.pages. This is the contract:
 *
 *   show(path, element)    draws the page with this path into the empty element, which is in the document. The promise is done
 *                          when the page can be read: {savable: whether it can be saved as a file,
 *                          filters: elements for the menu "Filters"}. Both can be left out. If there is no such page, or it
 *                          cannot be drawn, the promise fails. The frame also asks for pages that are in no list. An element that stays empty is a failure as well.
 *   leave()                the page goes, also one that failed or is not done. Its element is emptied afterwards.
 *   save(path, format)     saves the open page. format: csv or json.
 *   theme(dark)            the reader has changed the theme.
 *
 * All four are functions. Before the first call, runResults has the results of the scan. From a report server, lists of
 * resources are missing there. The pages open dialogs with Piarun.openDialog(name, element). To go to another page they set
 * location.hash or have a link; they do not listen to the address, and they change neither the title nor the menus.
 */
globalThis.Piarun ??= {}
{
    const hasPages = () => Boolean(Piarun.pages)

    /** Ours have no filters. Their files still come from the other pages, until ticket 42 has its own in step 3. */
    async function drawOwn(page, element) {
        await Piarun.drawResources(page, element, runResults)
        return {savable: hasPages()}
    }

    const isOwn = ({type}) => type !== undefined && Piarun.isDeclared(runResults.provider_code, type)

    async function drawOther({path}, element) {
        if (!hasPages()) throw new Error('This report has no pages for resources and findings.')
        return await Piarun.pages.show(path, element) ?? {}
    }

    /** Draw a page that readAddress() has found. An error says why there is nothing to read. */
    async function drawPage(page, element) {
        const {savable = false, filters = []} = await (isOwn(page) ? drawOwn : drawOther)(page, element)
        if (!element.hasChildNodes()) throw new Error('The page is empty.')
        return {savable, filters}
    }

    const leavePage = page => hasPages() && !isOwn(page) && Piarun.pages.leave()
    const savePage = (path, format) => Piarun.pages.save(path, format)
    const tellTheme = dark => hasPages() && Piarun.pages.theme(dark)

    Object.assign(Piarun, {drawPage, leavePage, savePage, tellTheme})
}
