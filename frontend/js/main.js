// document.addEventListener("DOMContentLoaded", () => {
//   const cards = document.querySelectorAll(".flow-card");
//   let currentIndex = 0;
//   let autoPlayTimer;

//   // Function to activate a specific card by index
//   const activateCard = (index) => {
//     cards.forEach((c) => c.classList.remove("active"));
//     cards[index].classList.add("active");
//     currentIndex = index;
//   };

//   // Function to move to the next card in the loop
//   const nextCard = () => {
//     let nextIndex = (currentIndex + 1) % cards.length;
//     activateCard(nextIndex);
//   };

//   // Start the 10-second automatic rotation
//   const startAutoPlay = () => {
//     autoPlayTimer = setInterval(nextCard, 10000);
//   };

//   // Reset timer when user manually interacts
//   const resetAutoPlay = () => {
//     clearInterval(autoPlayTimer);
//     startAutoPlay();
//   };

//   // Attach click listeners to all cards
//   cards.forEach((card, index) => {
//     card.addEventListener("click", function () {
//       activateCard(index);
//       resetAutoPlay(); // Pause and restart the 10s countdown
//     });
//   });

//   // Initialize the auto-play on load
//   startAutoPlay();
// });
// // --- LIGHT/DARK MODE TOGGLE LOGIC ---
// const themeToggle = document.getElementById("theme-toggle");
// const currentTheme = localStorage.getItem("theme");

// // Check if user previously saved a light-mode preference
// if (currentTheme === "light-mode") {
//   document.body.classList.add("light-mode");
//   themeToggle.checked = true;
// }

// // Listen for toggle clicks
// themeToggle.addEventListener("change", function (e) {
//   if (e.target.checked) {
//     document.body.classList.add("light-mode");
//     localStorage.setItem("theme", "light-mode"); // Save preference
//   } else {
//     document.body.classList.remove("light-mode");
//     localStorage.setItem("theme", "dark-mode"); // Save preference
//   }
// });

document.addEventListener("DOMContentLoaded", () => {
  // ==========================================
  // 1. GLOBAL LIGHT/DARK MODE LOGIC (All Pages)
  // ==========================================
  const themeToggle = document.getElementById("theme-toggle");
  const currentTheme = localStorage.getItem("theme");

  // Check if user previously saved a light-mode preference
  if (currentTheme === "light-mode") {
    document.body.classList.add("light-mode");
    if (themeToggle) {
      themeToggle.checked = true;
    }
  }

  // Listen for toggle clicks (if the toggle exists on the page)
  if (themeToggle) {
    themeToggle.addEventListener("change", function (e) {
      if (e.target.checked) {
        document.body.classList.add("light-mode");
        localStorage.setItem("theme", "light-mode"); // Save preference
      } else {
        document.body.classList.remove("light-mode");
        localStorage.setItem("theme", "dark-mode"); // Save preference
      }
    });
  }

  // ==========================================
  // 2. FLOWCHART ACCORDION LOGIC (Only index.html)
  // ==========================================
  const cards = document.querySelectorAll(".flow-card");

  // Only run the autoplay and click logic if the cards actually exist on this page
  if (cards.length > 0) {
    let currentIndex = 0;
    let autoPlayTimer;

    // Function to activate a specific card by index
    const activateCard = (index) => {
      cards.forEach((c) => c.classList.remove("active"));
      cards[index].classList.add("active");
      currentIndex = index;
    };

    // Function to move to the next card in the loop
    const nextCard = () => {
      let nextIndex = (currentIndex + 1) % cards.length;
      activateCard(nextIndex);
    };

    // Start the 10-second automatic rotation
    const startAutoPlay = () => {
      autoPlayTimer = setInterval(nextCard, 10000);
    };

    // Reset timer when user manually interacts
    const resetAutoPlay = () => {
      clearInterval(autoPlayTimer);
      startAutoPlay();
    };

    // Attach click listeners to all cards
    cards.forEach((card, index) => {
      card.addEventListener("click", function () {
        activateCard(index);
        resetAutoPlay(); // Pause and restart the 10s countdown
      });
    });

    // Initialize the auto-play on load
    startAutoPlay();
  }
});
