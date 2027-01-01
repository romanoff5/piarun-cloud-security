'use strict'
/* The pages that the frame does not draw itself. They come from scripts that the browser reads before those of the viewer,
 * which put them into Piarun.pages. This is the contract:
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

    /** Draw a page. An error says why there is nothing to read. */
    async function drawPage(path, element) {
        if (!hasPages()) throw new Error('This report has no pages for resources and findings.')
        const {savable = false, filters = []} = await Piarun.pages.show(path, element) ?? {}
        if (!element.hasChildNodes()) throw new Error('The page is empty.')
        return {savable, filters}
    }

    const leavePage = () => hasPages() && Piarun.pages.leave()
    const savePage = (path, format) => Piarun.pages.save(path, format)
    const tellTheme = dark => hasPages() && Piarun.pages.theme(dark)

    Object.assign(Piarun, {drawPage, leavePage, savePage, tellTheme})
}
