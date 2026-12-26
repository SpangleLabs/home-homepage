
function parseCookies() {
    const cookieMap = new Map();
    const cookieEntries = document.cookie.split(';');
    for (const cookieEntry of cookieEntries) {
        if (cookieEntry !== '') {
            const [key, value] = cookieEntry.trim().split("=");
            cookieMap.set(key, value);
        }
    }
    return cookieMap;
}

function writeCookies(cookieMap) {
    for (const [key, value] of cookieMap.entries()) {
        document.cookie = `${key}=${value}`;
    }
}

function setCookie(name, value) {
    const cookieMap = parseCookies();
    cookieMap.set(name, value);
    writeCookies(cookieMap);
}

function getCookie(name) {
    const cookieMap = parseCookies();
    return cookieMap.get(name);
}

function onSelectGroupBy() {
    // Determine which grouping to display
    let radioElem = document.querySelector('input[name="group-by"]:checked');
    if (radioElem === null) {
        radioElem = document.querySelector('input[name="group-by"]');
        radioElem.checked = true;
    }
    const radioValue = radioElem.value;
    // Set the right listing to be visible
    const groupedElems = document.getElementsByClassName('services-grouped-by');
    for (let elem of groupedElems) {
        if (elem.dataset.groupBy === radioValue) {
            elem.style.display = 'block';
        } else {
            elem.style.display = 'none';
        }
    }
    // Set up cookie
    setCookie('group-by', radioValue);
}

function setupGroupBy() {
    // Set up default group by value by cookie
    const selectedGroupBy = getCookie('group-by');
    let radioElem = document.querySelector(`input[name="group-by"][value="${selectedGroupBy}"]`);
    if (radioElem === null) {
        radioElem = document.querySelector('input[name="group-by"]');
    }
    radioElem.checked = true;
    // Set up category callback
    Array.from(document.querySelectorAll("#group-by-form input")).forEach((e) => e.addEventListener("change", onSelectGroupBy));
    // Run category callback to display the right grouping
    onSelectGroupBy();
}

function listFavs() {
    const favsString = getCookie("favs");
    let favs = [];
    if (favsString) {
        favs = favsString.split(",");
    }
    return favs
}

function saveFavs(favs) {
    const favsString = favs.join(",");
    setCookie("favs", favsString);
}

function toggleFavItem(event, favId) {
    event.preventDefault();
    event.stopImmediatePropagation();
    const favs = listFavs();
    if (favs.includes(favId)) {
        favs.splice(favs.indexOf(favId), 1);
    } else {
        favs.push(favId);
    }
    saveFavs(favs);
    displayFavorites();
}

function displayFavorites() {
    // Fetch the favs list
    const favs = listFavs();
    // Mark all service elements as not fav
    Array.from(document.querySelectorAll("div.grid-item")).forEach((e) => e.dataset.isFav = "false");
    // If no favs, hide favs list
    if (favs.length === 0) {
        document.getElementById("favs-listing").style.display = "none";
        return
    }
    // Set favs list visible
    document.getElementById("favs-listing").style.display = "block";
    // Populate favs grid
    const favsListingGrid = document.querySelector("#favs-listing .grid-container")
    favsListingGrid.innerHTML = "";
    for (const favId of favs) {
        const serviceElems = document.querySelectorAll(`div.grid-item[data-fav-id="${favId}"]`);
        // Mark all these services as favs in their respective grids
        serviceElems.forEach((e) => e.dataset.isFav = "true");
        // Add service to the favs grid
        if (serviceElems.length !== 0) {
            const favElem = serviceElems[0].cloneNode(true);
            favsListingGrid.appendChild(favElem);
        }
    }
}

function setupFavorites() {
    displayFavorites();
    // Setup callbacks
    Array.from(document.getElementsByClassName("fav-button")).forEach((elem) => {
        elem.addEventListener("click", (evt) => toggleFavItem(evt, elem.dataset.favId));
    });
}

function setup() {
    setupGroupBy();
    setupFavorites();
}

setup();
