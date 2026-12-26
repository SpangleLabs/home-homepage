
function parseCookies() {
    const cookieMap = new Map();
    const cookieEntries = document.cookie.split(';');
    for (const cookieEntry of cookieEntries) {
        if (cookieEntry !== '') {
            const [key, value] = cookieEntry.split("=");
            cookieMap.set(key, value);
        }
    }
    return cookieMap;
}

function writeCookies(cookieMap) {
    const cookieEntries = [];
    for (const [key, value] of cookieMap) {
        cookieEntries.push(`${key}=${value}`);
    }
    document.cookie = cookieEntries.join(';');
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

function setup() {
    // Set up default group by value by cookie
    const selectedGroupBy = getCookie('group-by');
    let radioElem = document.querySelector(`input[name="group-by"][value="${selectedGroupBy}"]`);
    if (radioElem === null) {
        radioElem = document.querySelector('input[name="group-by"]');
    }
    radioElem.checked = true;
    // Set up category callback
    Array.from(document.getElementById("group-by-form").getElementsByTagName("input")).forEach((x) => x.addEventListener("change", onSelectGroupBy));
    // Run category callback to display the right grouping
    onSelectGroupBy();
}

setup();
