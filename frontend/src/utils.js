export const getLink = (links, rel ) => {
    if (!links || !Array.isArray(links)) return null;

    const linkObj = links.find(link => link.rel === rel);
    if (!linkObj)
        return null;

    return linkObj.href;
}

export const cleanHateoasUrl = (fullHref, prefixToRemove) => {
    if (!fullHref) return '';
    if (fullHref.startsWith(prefixToRemove)) {
        return fullHref.substring(prefixToRemove.length);
    }
    return fullHref;
}