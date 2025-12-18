// Animation au scroll sur les éléments .reveal
    document.addEventListener('DOMContentLoaded', function () {
      const observer = new IntersectionObserver(function(entries){
        entries.forEach(entry => {
          if (entry.isIntersecting){
            entry.target.classList.add('show');
            observer.unobserve(entry.target);
          }
        });
      }, { threshold:0.15 });

      document.querySelectorAll('.reveal').forEach(el => observer.observe(el));
    });