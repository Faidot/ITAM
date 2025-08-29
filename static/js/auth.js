// Custom JS for authentication pages (login/signup)
document.addEventListener('mousemove', function(e) {
  var w = window.innerWidth;
  var h = window.innerHeight;
  var x = e.clientX / w;
  var y = e.clientY / h;
  var blob1 = document.querySelector('.blob1');
  var blob2 = document.querySelector('.blob2');
  var blob3 = document.querySelector('.blob3');
  if (blob1) {
    blob1.style.transform = `translate(${(x-0.5)*60}px, ${(y-0.5)*60}px)`;
  }
  if (blob2) {
    blob2.style.transform = `translate(${(x-0.5)*-40}px, ${(y-0.5)*-40}px)`;
  }
  if (blob3) {
    blob3.style.transform = `translate(${(x-0.5)*30}px, ${(y-0.5)*30}px)`;
  }
});
