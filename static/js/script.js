
var btn = document.getElementById("menuBtn");
var menu = document.getElementById("menu");
btn.onclick = function () {
  menu.classList.toggle("open");
};

var btn = document.getElementById("menuBtn");
var menu = document.getElementById("menu");

btn.onclick = function () {
    menu.classList.toggle("open");
};

var items = document.querySelectorAll(".section .container, .footer .container");

function showItems() {
    items.forEach(function (item) {
        if (item.getBoundingClientRect().top < window.innerHeight - 80) {
            item.classList.add("show");
        }
    });
}

window.onscroll = showItems;
showItems();