console.log("JS LOADED");

//Delulu button debugging
function feelingDelulu() {
    console.log("BUTTON WORKED");
    window.location.href = "everything.html?random=true";
}

// Handle search form submission
function handleSearch(event) {
    event.preventDefault();
    
    const query = document.getElementById('search-input').value.trim();
    
    if (!query) {
        return; 
    }
    
    // Redirect to everything.html 
    window.location.href = `everything.html?search=${encodeURIComponent(query)}`;
}
 
// On page load, check if we're on everything.html with a search query
document.addEventListener('DOMContentLoaded', function() {
    const urlParams = new URLSearchParams(window.location.search);
    initializeNewsroomFeeds();
    
    // check for tag filters and search filters
    const activeFilter = urlParams.get('filter');
    const searchQuery = urlParams.get('search');
    const randomMode = urlParams.get('random');
    
    // filter for tags
    if (activeFilter) {
        const capitalizedTagName = activeFilter.charAt(0).toUpperCase() + activeFilter.slice(1);
        document.getElementById('page-heading').innerText = `Filtered by: ${capitalizedTagName}`;
        applyGlobalFilter(activeFilter);
    }
    
    // filter for search queries
    if (searchQuery) {
        document.getElementById('page-heading').innerText = `Search results for: "${searchQuery}"`;
        applySearchFilter(searchQuery);
    }
// I'm feeling delulu
    if (randomMode === 'true') {
    const cards = document.querySelectorAll('.mix-item');

    if (cards.length > 0) {
        const randomIndex = Math.floor(Math.random() * cards.length);
        const randomCard = cards[randomIndex];

        cards.forEach(card => {
            card.classList.add('random-hidden');
        });

        function initializeNewsroomFeeds() {
            document.querySelectorAll('.newsroom-feed').forEach(feed => {
                const cards = Array.from(feed.querySelectorAll('.newsroom-item'));
                cards.sort((a, b) =>
                    Date.parse(b.dataset.publishedAt || '') - Date.parse(a.dataset.publishedAt || '')
                );
                cards.forEach(card => feed.appendChild(card));

                const controls = document.querySelector(`[data-feed-controls="${feed.id}"]`);
                const emptyMessage = feed.parentElement.querySelector('.newsroom-empty');
                if (emptyMessage) {
                    emptyMessage.hidden = cards.length > 0;
                }
                if (!controls) {
                    return;
                }

                const previous = controls.querySelector('[data-page-action="previous"]');
                const next = controls.querySelector('[data-page-action="next"]');
                const status = controls.querySelector('[data-page-status]');
                const pageCount = Math.max(1, Math.ceil(cards.length / 8));
                let page = 0;

                function renderPage() {
                    const start = page * 8;
                    cards.forEach((card, index) => {
                        card.hidden = index < start || index >= start + 8;
                    });
                    previous.disabled = page === 0;
                    next.disabled = page >= pageCount - 1;
                    status.textContent = `Page ${page + 1} of ${pageCount}`;
                }

                previous.addEventListener('click', () => {
                    if (page > 0) {
                        page -= 1;
                        renderPage();
                    }
                });
                next.addEventListener('click', () => {
                    if (page < pageCount - 1) {
                        page += 1;
                        renderPage();
                    }
                });
                renderPage();
            });
        }

        randomCard.classList.remove('random-hidden');

        randomCard.scrollIntoView({
            behavior: 'smooth',
            block: 'center'
        });
    }
}
    
});
 
// searches title, description, tags... to filter for search query
function applySearchFilter(query) {
    const items = document.querySelectorAll('.mix-item');
    const lowerQuery = query.toLowerCase();
    
    items.forEach(item => {
        // get item content and see if the query matches
        const title = item.querySelector('h3')?.textContent.toLowerCase() || '';
        const description = item.querySelector('p')?.textContent.toLowerCase() || '';
        const tagsString = item.getAttribute('data-tags') || '';

        const matchesTitle = title.includes(lowerQuery);
        const matchesDescription = description.includes(lowerQuery);
        const matchesTags = tagsString.toLowerCase().includes(lowerQuery);

        // Display if a match, else none
        if (matchesTitle || matchesDescription || matchesTags) {
            item.style.display = ''; 
        } else {
            item.style.display = 'none'; 
        }
    });
}

// general tag filter
    function applyGlobalFilter(category) {
  const items = document.querySelectorAll('.mix-item');
  
  items.forEach(item => {
    // gets and splits string of tags, then checks if the tag exists in the array
    const itemTags = item.getAttribute('data-tags') || "";
    const tagsArray = itemTags.split(" ");
    if (tagsArray.includes(category)) {
  item.style.display = ''; 
} else {
  item.style.display = 'none'; 
}
  });
}

