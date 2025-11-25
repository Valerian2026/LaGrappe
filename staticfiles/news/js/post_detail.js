  // petit helper pour ouvrir le formulaire de réponse sous le bon commentaire
  document.addEventListener("click", function(e){
    if(e.target.matches(".reply-btn")){
      e.preventDefault();
      const id = e.target.dataset.id;
      const zone = document.getElementById("reply-zone-"+id);
      zone?.classList.toggle("d-none");
      zone?.querySelector("textarea")?.focus();
    }
  });