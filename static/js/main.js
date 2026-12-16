/* =========================================================
   PRODUCTION-READY MAIN.JS
   Refactored For:
   - Performance
   - Security
   - Maintainability
   - Scalability
   - UX
========================================================= */

/* =========================================================
   CONFIG
========================================================= */

const DEBUG = false;

const API = {
    categories: '/api/categories/',
    search: '/api/search/',
    addCart: '/api/cart/add/',
    removeCart: '/api/cart/remove/',
    clearCart: '/api/cart/clear/',
    cartCount: '/api/cart/count/',
    makes: '/api/makes/',
    models: '/api/models/',
    years: '/api/years/',
    engines: '/api/engines/',
    pay: '/api/pay/',
    cancelOrder: '/api/cancel-order/',
};

/* =========================================================
   GLOBAL STATE
========================================================= */

const state = {
    searchTimer: null,
    searchController: null,
};

/* =========================================================
   HELPERS
========================================================= */

function log(...args) {
    if (DEBUG) console.log(...args);
}

function $(id) {
    return document.getElementById(id);
}

function escapeHTML(str = "") {
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function showLoader(show = true) {
    const loader = $('loader');

    if (loader) {
        loader.style.display = show ? 'block' : 'none';
    }
}

function getCSRFToken() {
    return document.cookie
        .split('; ')
        .find(row => row.startsWith('csrftoken'))
        ?.split('=')[1];
}

async function fetchJSON(url, options = {}) {

    const response = await fetch(url, options);

    if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
    }

    return response.json();
}

function debounce(fn, delay = 400) {

    clearTimeout(state.searchTimer);

    state.searchTimer = setTimeout(fn, delay);
}

/* =========================================================
   FILTERS / STATE
========================================================= */

function getFilters(page = 1) {

    /*
     * Header search field
     *
     * Used on pages such as the homepage/shop.
     */
    const headerQuery =
        $('searchInput')
            ?.value
            ?.trim() || '';


    /*
     * Search-results page query
     *
     * The original query is stored in a hidden field.
     */
    const searchPageQuery =
        $('searchQuery')
            ?.value
            ?.trim() || '';


    /*
     * Sidebar search field
     *
     * Used when searching directly from the results page.
     */
    const sidebarQuery =
        $('sidebarSearch')
            ?.value
            ?.trim() || '';


    /*
     * Part-name filter
     */
    const partName =
        $('partName')
            ?.value
            ?.trim() || '';


    /*
     * Determine the active query.
     *
     * Priority:
     *
     * 1. Explicit part/search input
     * 2. Existing search query
     * 3. Header search
     */
    const query =
        sidebarQuery ||
        searchPageQuery ||
        headerQuery;


    return {

        q: query,

        make:
            $('make')
                ?.value || '',

        model:
            $('model')
                ?.value || '',

        year:
            $('year')
                ?.value || '',

        engine:
            $('engine')
                ?.value || '',

        category:
            getCurrentCategory(),

        part_name:
            partName,

        min_price:
            $('minPrice')
                ?.value || '',

        max_price:
            $('maxPrice')
                ?.value || '',

        page

    };
}


function hasActiveFilters() {

    const filters = getFilters();

    return Boolean(

        filters.q ||

        filters.make ||

        filters.model ||

        filters.year ||

        filters.engine ||

        filters.category ||

        filters.part_name ||

        filters.min_price ||

        filters.max_price

    );
}

// function hasActiveFilters() {
//
//     const filters = getFilters();
//
//     return (
//
//         filters.q ||
//
//         filters.make ||
//
//         filters.model ||
//
//         filters.year ||
//
//         filters.engine ||
//
//         filters.category ||
//
//         filters.part_name
//
//     );
// }

/* =========================================================
   CATEGORY
========================================================= */

function getCurrentCategory() {

    const hidden = $('selected-category-slug');

    if (hidden?.value) {
        return hidden.value;
    }

    const match =
        window.location.pathname.match(
            /\/category\/([^\/]+)\//
        );

    if (match) {
        return match[1];
    }

    return $('category')?.value || "";
}

async function loadCategories() {

    const select = $('category');

    if (!select) return;

    try {

        const categories =
            await fetchJSON(API.categories);

        const currentCategory =
            getCurrentCategory();

        const options = categories.map(category => `

            <option
                value="${escapeHTML(category.slug)}"
                ${category.slug === currentCategory ? 'selected' : ''}>

                ${escapeHTML(category.name)}

            </option>

        `).join('');

        select.innerHTML = `
            <option value="">
                All Categories
            </option>

            ${options}
        `;

    } catch (error) {

        console.error(
            'Category loading failed',
            error
        );
    }
}

function goToCategory() {

    const slug = $('category')?.value;

    window.location.href =
        slug
            ? `/category/${slug}/`
            : "/";
}

/* =========================================================
   SEARCH
========================================================= */

function triggerSearch() {
    searchParts(1);
}

function handleSearchKey(event) {

    if (event.key === 'Enter') {

        event.preventDefault();

        searchParts(1);

        return;
    }

    debounce(() => searchParts(1));
}

function submitHeaderSearch(event) {

    event.preventDefault();

    const query =
        $('searchInput')
            ?.value
            ?.trim();

    if (!query) return;

    window.location.href =
        `/search/?q=${encodeURIComponent(query)}`;
}

function submitGlobalSearch(event) {

    event.preventDefault();

    const query =
        $('globalSearchInput')
            ?.value
            ?.trim();

    if (!query) return;

    window.location.href =
        `/shop/?q=${encodeURIComponent(query)}`;
}

async function searchParts(page = 1) {

    const resultsContainer = $('results');

    if (!resultsContainer) return;

    // ================= CANCEL PREVIOUS REQUEST =================

    if (state.searchController) {

        state.searchController.abort();

    }

    state.searchController =
        new AbortController();

    showLoader(true);

    // ================= BUILD FILTERS =================

    const filters = getFilters(page);

    const params =
        new URLSearchParams(filters);

    // ================= BRANDS =================

    document
        .querySelectorAll('.brand-filter:checked')
        .forEach(el => {

            params.append(
                'brands[]',
                el.value
            );

        });

    // ================= CONDITIONS =================

    document
        .querySelectorAll('.condition-filter:checked')
        .forEach(el => {

            params.append(
                'conditions[]',
                el.value
            );

        });

    try {

        // ================= FETCH =================

        const response = await fetch(

            `${API.search}?${params.toString()}`,

            {
                signal:
                    state.searchController.signal
            }
        );

        // ================= HTTP ERRORS =================

        if (!response.ok) {

            throw new Error(
                `HTTP Error: ${response.status}`
            );

        }

        // ================= PARSE JSON =================

        const data = await response.json();

        // ================= BACKEND ERRORS =================

        if (data.success === false) {

            throw new Error(
                data.error || 'Search failed'
            );

        }

        // ================= NO RESULTS =================

        if (data.count === 0) {

            const paginationContainer =
                document.getElementById('pagination');

            if (paginationContainer) {
                paginationContainer.innerHTML = '';
            }

            // Mark the page as a no-results state
            document
                .querySelector(".shop-layout")
                .classList.add("no-results-state");

            resultsContainer.innerHTML = `
                <div class="search-results-empty">

                    <div class="search-results-empty-icon">
                        <i class="fas fa-search"></i>
                    </div>

                    <h2>
                        No matching parts found
                    </h2>

                    <p class="search-results-empty-query">
                        No exact matches found for:
                        <strong>"${escapeHTML(data.query)}"</strong>
                    </p>

                    <p class="search-results-empty-description">
                        Can't find what you're looking for?
                        <br>
                        Request the part and we'll source it for you.
                    </p>

                    <div class="search-results-empty-actions">

                        <a
                            href="/request-part/?q=${encodeURIComponent(data.query)}"
                            class="request-btn"
                        >
                            <i class="fas fa-paper-plane"></i>
                            Request This Part
                        </a>

                    </div>

                </div>

                ${data.suggestions_html || ''}
            `;

            return;
        }

        // ================= VALIDATE HTML =================

        if (typeof data.html !== 'string') {

            throw new Error(
                'Invalid HTML response from server'
            );

        }

        // ================= CLEAR NO-RESULTS STATE =================

        document
            .querySelector(".shop-layout")
            ?.classList.remove("no-results-state");


        // ================= RENDER DJANGO PARTIAL =================

        resultsContainer.innerHTML =
            data.html;

        // ================= PAGINATION =================

        const currentPage =
            parseInt(data.current_page, 10) || 1;

        const totalPages =
            parseInt(data.total_pages, 10) || 1;

        renderPagination(
            currentPage,
            totalPages
        );

        // ================= UI UPDATES =================

        updateVehicleSummary();

        updatePromotionsVisibility();

    } catch (error) {

        // Ignore aborted requests

        if (error.name === 'AbortError') {
            return;
        }

        console.error(
            'PRODUCT SEARCH ERROR:',
            error
        );

        resultsContainer.innerHTML = `

            <div class="empty-results">

                <h2>
                    Unable To Load Products
                </h2>

                <p>
                    ${escapeHTML(error.message)}
                </p>

            </div>

        `;

        showToast(
            'Product loading failed ❌',
            'error'
        );

    } finally {

        showLoader(false);

    }
}

/* =========================================================
   HEADING
========================================================= */

function updateHeading(data) {

    const heading = $('heading');

    if (!heading) return;

    const query =
        $('searchInput')
            ?.value
            ?.trim();

    if (query) {

        heading.innerText =
            `Search Results for "${query}"`;

    } else if (data.category?.name) {

        heading.innerText =
            data.category.name;

    } else {

        heading.innerText =
            'All Parts';
    }

    const desc =
        $('category-description');

    if (desc && data.category) {

        desc.innerHTML = `
            <p>
                ${escapeHTML(
                    data.category.description || ""
                )}
            </p>
        `;
    }
}

/* =========================================================
   PAGINATION
========================================================= */

function renderPagination(current, total) {

    const container =
        document.getElementById('pagination');

    if (!container) {
        return;
    }

    current =
        parseInt(current, 10) || 1;

    total =
        parseInt(total, 10) || 1;


    /* =====================================================
       NO PAGINATION REQUIRED
    ===================================================== */

    if (total <= 1) {

        container.innerHTML = '';

        return;
    }


    let html = '';


    /* =====================================================
       PREVIOUS BUTTON
    ===================================================== */

    if (current > 1) {

        html += `
            <button
                type="button"
                class="pagination-btn pagination-prev"
                data-page="${current - 1}"
                aria-label="Previous page"
            >
                &laquo;
            </button>
        `;
    }


    /* =====================================================
       PAGE RANGE
    ===================================================== */

    const visiblePages = 7;

    let start = Math.max(
        1,
        current - Math.floor(visiblePages / 2)
    );

    let end = Math.min(
        total,
        start + visiblePages - 1
    );


    /* =====================================================
       SHIFT RANGE WHEN NEAR THE END
    ===================================================== */

    if ((end - start + 1) < visiblePages) {

        start = Math.max(
            1,
            end - visiblePages + 1
        );
    }


    /* =====================================================
       FIRST PAGE
    ===================================================== */

    if (start > 1) {

        html += `
            <button
                type="button"
                class="pagination-btn"
                data-page="1"
                aria-label="Page 1"
            >
                1
            </button>
        `;


        if (start > 2) {

            html += `
                <span
                    class="pagination-dots"
                    aria-hidden="true"
                >
                    ...
                </span>
            `;
        }
    }


    /* =====================================================
       VISIBLE PAGE NUMBERS
    ===================================================== */

    for (
        let page = start;
        page <= end;
        page++
    ) {

        html += `
            <button
                type="button"
                class="pagination-btn ${page === current ? 'active-page' : ''}"
                data-page="${page}"
                aria-label="Page ${page}"
                ${page === current ? 'aria-current="page"' : ''}
            >
                ${page}
            </button>
        `;
    }


    /* =====================================================
       LAST PAGE
    ===================================================== */

    if (end < total) {

        if (end < total - 1) {

            html += `
                <span
                    class="pagination-dots"
                    aria-hidden="true"
                >
                    ...
                </span>
            `;
        }


        html += `
            <button
                type="button"
                class="pagination-btn ${current === total ? 'active-page' : ''}"
                data-page="${total}"
                aria-label="Page ${total}"
                ${current === total ? 'aria-current="page"' : ''}
            >
                ${total}
            </button>
        `;
    }


    /* =====================================================
       NEXT BUTTON
    ===================================================== */

    if (current < total) {

        html += `
            <button
                type="button"
                class="pagination-btn pagination-next"
                data-page="${current + 1}"
                aria-label="Next page"
            >
                &raquo;
            </button>
        `;
    }


    /* =====================================================
       RENDER
    ===================================================== */

    container.innerHTML = html;
}

/* =========================================================
   VEHICLE SUMMARY
========================================================= */

function updateVehicleSummary() {

    const summary =
        $('activeVehicleSummary');

    if (!summary) return;

    const filters =
        getFilters();

    const values = [

        filters.make,
        filters.model,
        filters.year,
        filters.engine

    ];

    const categoryText =
        $('category')
            ?.selectedOptions?.[0]
            ?.textContent
            ?.trim();

    if (
        filters.category &&
        categoryText
    ) {

        values.push(
            categoryText
        );

    }

    if (filters.part_name) {

        values.push(
            filters.part_name
        );

    }

    const activeValues =
        values.filter(Boolean);

    if (!activeValues.length) {

        summary.style.display =
            'none';

        return;

    }

    summary.style.display =
        'flex';

    summary.innerHTML = `

        <div>

            Showing parts for:

            <span>
                ${escapeHTML(
                    activeValues.join(' • ')
                )}
            </span>

        </div>

        <button
            class="clear-filter-btn"
            id="clearVehicleFiltersBtn">

            Clear Filters

        </button>

    `;
}

function lockVehicleMake(make){

    const makeSelect =
        document.getElementById(
            'make'
        );

    if(!makeSelect){
        return;
    }

    const wrapper =
        makeSelect.parentElement;

    makeSelect.style.display =
        'none';

    const existing =
        document.getElementById(
            'lockedVehicleMake'
        );

    if(existing){
        return;
    }

    const badge =
        document.createElement(
            'div'
        );

    badge.id =
        'lockedVehicleMake';

    badge.className =
        'locked-vehicle-make';

    badge.innerHTML = `
        ${make} ✓
    `;

    wrapper.prepend(
        badge
    );
}

function clearVehicleFilters() {

    [

        'make',

        'model',

        'year',

        'engine',

        'category'

    ].forEach(id => {

        const el = $(id);

        if (el) {

            el.value = '';

        }

    });

    const partSearch =
        $('partSearch');

    if (partSearch) {

        partSearch.value = '';

    }

    updateVehicleSummary();

    searchParts(1);
}
function updatePromotionsVisibility() {

    const promotions =
        $('homepagePromotions');

    if (!promotions) return;

    promotions.style.display =
        hasActiveFilters()
            ? 'none'
            : 'block';
}

function updateShopHeading(){

    const params =
        new URLSearchParams(
            window.location.search
        );

    const make =
        params.get('make');

    if(!make){
        return;
    }

    const title =
        document.getElementById(
            'shopPageTitle'
        );

    const subtitle =
        document.getElementById(
            'shopPageSubtitle'
        );

    if(title){

        title.innerText =
            `${make} Parts`;

    }

    if(subtitle){

        subtitle.innerText =
            `Browse genuine and aftermarket ${make} parts.`;

    }
}

/* =========================================================
   CART
========================================================= */

async function addToCart(partNumber) {

    try {

        const data = await fetchJSON(

            API.addCart,

            {
                method: 'POST',

                headers: {
                    'Content-Type':
                        'application/json',

                    'X-CSRFToken':
                        getCSRFToken()
                },

                body: JSON.stringify({
                    part_number: partNumber
                })
            }
        );

        updateCartCount(
            data.cart_count || 0
        );

        showToast(
            'Added to cart ✅',
            'success'
        );

    } catch (error) {

        console.error(error);

        showToast(
            'Failed to add to cart ❌',
            'error'
        );
    }
}

async function removeFromCart(partNumber) {

    try {

        const data = await fetchJSON(

            API.removeCart,

            {
                method: 'POST',

                headers: {
                    'Content-Type':
                        'application/json',

                    'X-CSRFToken':
                        getCSRFToken()
                },

                body: JSON.stringify({
                    part_number: partNumber
                })
            }
        );

        /*
         * Update header cart count
         */
        updateCartCount(
            data.cart_count || 0
        );

        /*
         * Remove the item card
         */
        const row =
            document.querySelector(
                `[data-cart-item="${partNumber}"]`
            );

        if (row) {
            row.remove();
        }

        /*
         * If the cart is now empty,
         * display the empty-cart state.
         */
        if (
            data.cart_count === 0 &&
            document.querySelector('.cart-page')
        ) {

            const cartWrapper =
                document.querySelector(
                    '.cart-wrapper'
                );

            if (cartWrapper) {

                cartWrapper.outerHTML = `
                    <div class="empty-cart-card">

                        <div class="empty-icon">
                            🛒
                        </div>

                        <h3>Your Cart Is Empty</h3>

                        <p>
                            Browse our collection of
                            auto spare parts and accessories.
                        </p>

                        <a href="/shop/" class="shop-btn">
                            Start Shopping
                        </a>

                    </div>
                `;
            }
        }

        showToast(
            'Item removed successfully',
            'success'
        );

    } catch (error) {

        console.error(
            'Remove from cart failed:',
            error
        );

        showToast(
            'Remove failed ❌',
            'error'
        );
    }
}

async function clearCart() {

    try {

        const data = await fetchJSON(

            API.clearCart,

            {
                method: 'POST',

                headers: {
                    'Content-Type':
                        'application/json',

                    'X-CSRFToken':
                        getCSRFToken()
                },

                body: JSON.stringify({})
            }
        );

        /*
         * Update header cart count
         */
        updateCartCount(
            data.cart_count || 0
        );

        /*
         * Replace the cart contents
         * with the empty-cart state.
         */
        const cartPage =
            document.querySelector('.cart-page');

        if (cartPage) {

            const cartWrapper =
                cartPage.querySelector('.cart-wrapper');

            if (cartWrapper) {

                cartWrapper.outerHTML = `
                    <div class="empty-cart-card">

                        <div class="empty-icon">
                            🛒
                        </div>

                        <h3>Your Cart Is Empty</h3>

                        <p>
                            Browse our collection of
                            auto spare parts and accessories.
                        </p>

                        <a href="/shop/" class="shop-btn">
                            Start Shopping
                        </a>

                    </div>
                `;
            }
        }

        /*
         * Success message
         */
        showToast(
            'Cart cleared successfully ✅',
            'success'
        );

    } catch (error) {

        console.error(
            'Clear cart failed:',
            error
        );

        showToast(
            'Failed to clear cart ❌',
            'error'
        );
    }
}

function updateCartCount(count) {

    const el = $('cart-count');

    if (el) {
        el.innerText = count;
    }
}

async function loadCartCount() {

    try {

        const data =
            await fetchJSON(API.cartCount);

        updateCartCount(
            data.cart_count || 0
        );

    } catch (error) {

        console.error(
            'Cart count load failed',
            error
        );
    }
}

/* =========================================================
   DROPDOWNS
========================================================= */

function resetDropdown(id, placeholder) {

    const el = $(id);

    if (!el) return;

    el.innerHTML =
        `<option value="">${placeholder}</option>`;
}

async function populateDropdown(

    id,
    values,
    placeholder

) {

    const el = $(id);

    if (!el) return;

    const html = values.map(value => `
        <option value="${escapeHTML(value)}">
            ${escapeHTML(value)}
        </option>
    `).join('');

    el.innerHTML = `
        <option value="">
            ${placeholder}
        </option>

        ${html}
    `;
}

async function loadMakes() {

    try {

        const makes =
            await fetchJSON(
                API.makes
            );

        populateDropdown(
            'make',
            makes,
            'Make'
        );

        const params =
            new URLSearchParams(
                window.location.search
            );

        const selectedMake =
            params.get('make');

        if (
            selectedMake &&
            $('make')
        ) {

            $('make').value =
                selectedMake;

            loadModels();

            updateVehicleSummary();

            searchParts(1);
        }

    } catch (error) {

        console.error(error);

    }
}

async function loadModels() {

    const make = $('make')?.value;

    if (!make) {

        resetDropdown(
            'model',
            'Model'
        );

        resetDropdown(
            'year',
            'Year'
        );

        resetDropdown(
            'engine',
            'Engine'
        );

        searchParts(1);

        return;
    }

    try {

        const models =
            await fetchJSON(
                `${API.models}?make=${encodeURIComponent(make)}`
            );

        populateDropdown(
            'model',
            models,
            'Model'
        );

    } catch (error) {

        console.error(error);
    }
}

async function loadYears() {

    const make = $('make')?.value;
    const model = $('model')?.value;

    if (!make || !model) {

        resetDropdown(
            'year',
            'Year'
        );

        resetDropdown(
            'engine',
            'Engine'
        );

        searchParts(1);

        return;
    }

    try {

        const years =
            await fetchJSON(

                `${API.years}?make=${encodeURIComponent(make)}&model=${encodeURIComponent(model)}`
            );

        populateDropdown(
            'year',
            years,
            'Year'
        );

    } catch (error) {

        console.error(error);
    }
}

async function loadEngines() {

    const make = $('make')?.value;
    const model = $('model')?.value;
    const year = $('year')?.value;

    if (
        !make ||
        !model ||
        !year
    ) {

        resetDropdown(
            'engine',
            'Engine'
        );

        searchParts(1);

        return;
    }

    try {

        const engines =
            await fetchJSON(

                `${API.engines}?make=${encodeURIComponent(make)}&model=${encodeURIComponent(model)}&year=${encodeURIComponent(year)}`
            );

        populateDropdown(
            'engine',
            engines,
            'Engine'
        );

    } catch (error) {

        console.error(error);
    }
}

/* =========================================================
   VEHICLE SELECTOR
========================================================= */

function initializeVehicleSelector(options = {}) {

    const config = {

        hiddenFields: false,

        validateOnSubmit: false,

        formId: null,

        ...options

    };

    const makeSelect = $('make');
    const modelSelect = $('model');
    const yearSelect = $('year');
    const engineSelect = $('engine');

    if (
        !makeSelect ||
        !modelSelect ||
        !yearSelect ||
        !engineSelect
    ){
        return;
    }

    makeSelect.addEventListener(
        'change',
        onMakeChanged
    );

    modelSelect.addEventListener(
        'change',
        onModelChanged
    );

    yearSelect.addEventListener(
        'change',
        onYearChanged
    );

    engineSelect.addEventListener(
        'change',
        onEngineChanged
    );

    if(
        config.validateOnSubmit &&
        config.formId
    ){

        const form =
            $(config.formId);

        if(form){

            form.addEventListener(
                'submit',
                validateVehicleSelection
            );

        }

    }

    function onMakeChanged(){

        loadModels();

        syncVehicleFields();

        updateVehicleSummary();

    }

    function onModelChanged(){

        loadYears();

        syncVehicleFields();

        updateVehicleSummary();

    }

    function onYearChanged(){

        loadEngines();

        syncVehicleFields();

        updateVehicleSummary();

    }

    function onEngineChanged(){

        syncVehicleFields();

        updateVehicleSummary();

    }

}

function syncVehicleFields(){

    const vehicleMake =
        $('id_vehicle_make');

    const vehicleModel =
        $('id_vehicle_model');

    const vehicleYear =
        $('id_vehicle_year');

    const engineSize =
        $('id_engine_size');

    const fuelType =
        $('id_fuel_type');

    if(vehicleMake){

        vehicleMake.value =
            $('make')?.value || "";

    }

    if(vehicleModel){

        vehicleModel.value =
            $('model')?.value || "";

    }

    if(vehicleYear){

        vehicleYear.value =
            $('year')?.value || "";

    }

    if(engineSize){

        engineSize.value =
            $('engine')?.value || "";

    }

    if(fuelType){

        const option =
            $('engine')
                ?.selectedOptions?.[0];

        fuelType.value =
            option?.dataset?.fuel || "";

    }

}

function validateVehicleSelection(event) {

    const make =
        $('make')?.value;

    const model =
        $('model')?.value;

    if (
        !make ||
        !model
    ) {

        event.preventDefault();

        showToast(
            'Please select your vehicle make and model.',
            'warning'
        );

        return;

    }

    syncVehicleFields();

}

function initialiseFileUploads() {

    const uploads = [

        {
            input: "id_part_photo",
            label: "part-photo-name"
        },

        {
            input: "id_old_part_photo",
            label: "old-part-name"
        },

        {
            input: "id_vin_photo",
            label: "vin-photo-name"
        }

    ];

    uploads.forEach(item => {

        const input = document.getElementById(item.input);

        const label = document.getElementById(item.label);

        if (!input || !label) return;

        input.addEventListener("change", function () {

            if (this.files.length) {

                label.textContent = this.files[0].name;

            } else {

                label.textContent = "No file selected";

            }

        });

    });

}

document.addEventListener(
    "DOMContentLoaded",
    initialiseFileUploads
);

/* =========================================================
   PAYMENT
========================================================= */

function collectCheckoutData() {

    const deliveryType =
        $('delivery_type')?.value || 'pickup';

    return {

        first_name:
            $('first_name')?.value || "",

        last_name:
            $('last_name')?.value || "",

        email:
            $('email')?.value || "",

        phone:
            $('phone')?.value || "",

        delivery_type:
            deliveryType,

        station:
            $('station')?.value || "",

        address:
            $('address')?.value || "",

        city:

            deliveryType === 'delivery'

                ? $('city')?.value || ""

                : $('citySelect')?.value || "",

        payment_method:
            $('paymentMethod')?.value || 'mpesa'
    };
}

function validateCheckout(data) {

    if (!data.phone) {

        showToast(
            'Enter phone number',
            'warning'
        );

        return false;
    }

    return true;
}

async function payNow() {

    const firstName =
    document.getElementById('first_name').value.trim();

    const lastName =
        document.getElementById('last_name').value.trim();

    const email =
        document.getElementById('email').value.trim();

    const phone =
        document.getElementById('phone').value.trim();

    const payload =
        collectCheckoutData();

    if (!firstName) {

        alert("Enter your first name");

        return;
    }

    if (!lastName) {

        alert("Enter your last name");

        return;
    }

    if (!email) {

        alert("Enter your email address");

        return;
    }

    if (!phone) {

        alert("Enter your phone number");

        return;
    }

    if (!validateCheckout(payload)) {
        return;
    }

    try {

        const data = await fetchJSON(

            API.pay,

            {
                method: 'POST',

                headers: {
                    'Content-Type':
                        'application/json',

                    'X-CSRFToken':
                        getCSRFToken()
                },

                body:
                    JSON.stringify(payload)
            }
        );

        if (data.error) {

            showToast(
                data.error,
                'error'
            );

            return;
        }

        localStorage.setItem(
            'last_order_id',
            data.order_id
        );

        showToast(

            payload.payment_method === 'cod'

                ? 'Order placed successfully ✅'

                : 'STK Push sent 📲',

            'success'
        );

        window.location.href =
            `/track-order/?invoice=${data.invoice}`;

    } catch (error) {

        console.error(error);

        showToast(
            'Payment failed ❌',
            'error'
        );
    }
}

async function cancelPayment() {

    if (!confirm("Cancel this payment session?")) {
        return;
    }

    try {

        /*
        Future API call:
        /api/payment/cancel/
        */

        setPaymentStatus(
            'status-cancelled',
            'Cancelled'
        );

        document.getElementById(
            'payBtn'
        ).disabled = false;

        document.getElementById(
            'verifyBtn'
        ).disabled = true;

        document.getElementById(
            'completeBtn'
        ).disabled = true;

        document.getElementById(
            'cancelBtn'
        ).disabled = true;

        showToast(
            "Payment session cancelled."
        );

    }

    catch(err){

        console.error(err);

    }

}

async function completePayment() {

    const btn =
        document.getElementById('completeBtn');

    btn.disabled = true;

    btn.innerHTML = `
        <span class="spinner"></span>
        Confirming...
    `;

    try {

        const res =
            await fetch(
                '/api/payment/status/'
            );

        const data =
            await res.json();

        if (data.status === "SUCCESS") {

            setPaymentStatus(
                'status-paid',
                'Payment Received'
            );

            showToast(
                "Payment confirmed ✓"
            );

            setTimeout(() => {

                window.location =
                    "/order-success/";

            }, 1500);
        }

        else {

            btn.disabled = false;

            btn.innerHTML =
                "Complete";

            showToast(
                "Payment not yet received."
            );
        }

    }

    catch(err){

        console.error(err);

        btn.disabled = false;

        btn.innerHTML =
            "Complete";

    }

}

async function verifyPayment() {

    try {

        const res =
            await fetch(
                '/api/payment/status/'
            );

        const data =
            await res.json();

        if (data.status === 'SUCCESS') {

            setPaymentStatus(
                'status-paid',
                'Payment Received'
            );

            showToast(
                'Payment received ✓'
            );

        } else {

            showToast(
                'Payment not yet received.'
            );

        }

    }

    catch(err){

        console.error(err);

    }

}

async function cancelOrder() {

    const orderId =
        localStorage.getItem(
            'last_order_id'
        );

    if (!orderId) return;

    try {

        const data = await fetchJSON(

            API.cancelOrder,

            {
                method: 'POST',

                headers: {
                    'Content-Type':
                        'application/json',

                    'X-CSRFToken':
                        getCSRFToken()
                },

                body: JSON.stringify({
                    order_id: orderId
                })
            }
        );

        alert(
            data.message ||
            data.error
        );

    } catch (error) {

        console.error(error);
    }
}

/* =========================================================
   TOAST
========================================================= */

function showToast(

    message,
    type = 'success'

) {

    const existing =
        document.querySelector('.toast');

    if (existing) {
        existing.remove();
    }

    const toast =
        document.createElement('div');

    toast.className =
        `toast toast-${type}`;

    toast.setAttribute(
        'role',
        'alert'
    );

    toast.innerText = message;

    document.body.appendChild(toast);

    setTimeout(() => {

        toast.remove();

    }, 3000);
}

/* =========================================================
   EVENT DELEGATION
========================================================= */

document.addEventListener('click', event => {

    // const cartBtn =
    //     event.target.closest('.cart-btn');
    //
    // if (cartBtn) {
    //
    //     addToCart(
    //         cartBtn.dataset.part
    //     );
    // }

    const viewBtn =
        event.target.closest('.view-btn');

    if (viewBtn) {

        window.location.href =
            `/part/${viewBtn.dataset.part}/`;
    }

    const pageBtn =
        event.target.closest('.pagination-btn');

    if (pageBtn) {

        searchParts(
            Number(pageBtn.dataset.page)
        );
    }

    if (
        event.target.id ===
        'clearVehicleFiltersBtn'
    ) {

        clearVehicleFilters();
    }
});

/* =========================================================
   CATEGORY SCROLL
========================================================= */

function initializeCategoryScroll() {

    const scrollContainer =
        document.querySelector(
            '.category-scroll'
        );

    const leftBtn =
        document.querySelector(
            '.left-arrow'
        );

    const rightBtn =
        document.querySelector(
            '.right-arrow'
        );

    if (
        !scrollContainer ||
        !leftBtn ||
        !rightBtn
    ) {
        return;
    }

    rightBtn.addEventListener(

        'click',

        () => {

            scrollContainer.scrollBy({
                left: 340,
                behavior: 'smooth'
            });
        }
    );

    leftBtn.addEventListener(

        'click',

        () => {

            scrollContainer.scrollBy({
                left: -340,
                behavior: 'smooth'
            });
        }
    );
}

/* =========================================================
   VEHICLE CAROUSEL
========================================================= */

function initializeVehicleCarousel(){

    const container =
        document.getElementById(
            'vehicleScroll'
        );

    const left =
        document.querySelector(
            '.vehicle-left'
        );

    const right =
        document.querySelector(
            '.vehicle-right'
        );

    if(
        !container ||
        !left ||
        !right
    ){
        return;
    }

    right.addEventListener(
        'click',
        () => {

            container.scrollBy({

                left:420,

                behavior:'smooth'

            });

        }
    );

    left.addEventListener(
        'click',
        () => {

            container.scrollBy({

                left:-420,

                behavior:'smooth'

            });

        }
    );

}

function scrollToResultsIfVehicleSelected(){

    const params =
        new URLSearchParams(
            window.location.search
        );

    const make =
        params.get('make');

    if(
        !make ||
        !document.getElementById('results')
    ){
        return;
    }

    setTimeout(() => {

        document
            .getElementById('results')
            .scrollIntoView({

                behavior:'smooth',
                block:'start'

            });

    }, 500);
}

/* =========================================================
   PAYMENT UI
========================================================= */

function initializePaymentUI() {

    const paymentSelect =
        $('paymentMethod');

    const payBtn =
        $('payBtn');

    if (
        !paymentSelect ||
        !payBtn
    ) {
        return;
    }

    paymentSelect.addEventListener(

        'change',

        function () {

            payBtn.innerText =

                this.value === 'cod'

                    ? 'Place Order (Pay on Delivery)'

                    : 'Confirm & Pay';
        }
    );
}

/* =========================================================
   INITIALIZATION
========================================================= */

document.addEventListener(

    'DOMContentLoaded',

    () => {

        loadMakes();

        loadCategories();

        loadCartCount();

        initializeCategoryScroll();

        scrollToResultsIfVehicleSelected();

        initializeVehicleCarousel();

        initializeVehicleSelector({

            hiddenFields:false,

            validateOnSubmit:false

        });

        initializeVehicleSelector({

            hiddenFields:true,

            validateOnSubmit:true,

            formId:"requestPartForm"

        });

        updateShopHeading();

        initializePaymentUI();

        const query =
            new URLSearchParams(
                window.location.search
            ).get('q');

        if (query) {

            const searchInput =
                $('searchInput');

            const globalSearch =
                $('globalSearchInput');

            if (searchInput) {
                searchInput.value = query;
            }

            if (globalSearch) {
                globalSearch.value = query;
            }
        }

        if ($('results')) {
            searchParts(1);
        }

    }
);