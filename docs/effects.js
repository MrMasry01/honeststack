/* Small interactions for the home drawing and the scope check. Nothing is sent or stored. */
(function(){
var still=matchMedia("(prefers-reduced-motion:reduce)");

/* Home: highlight travels between the three findings, following the pointer */
var svg=document.querySelector(".hero figure svg");
if(svg&&svg.querySelector(".lens")){
 var lens=svg.querySelector(".lens"),glow=svg.querySelector(".glow"),finds=[].slice.call(svg.querySelectorAll(".find"));
 var spots=[[122,30],[172,64],[250,38]],timers=[],frame=0;
 var read=function(i){
  lens.style.y=spots[i][0]+"px";lens.style.height=spots[i][1]+"px";
  finds.forEach(function(f,n){f.classList.toggle("on",n===i)});
  svg.classList.add("reading");
 };
 var rest=function(){svg.classList.remove("reading","lit")};
 var stop=function(){timers.forEach(clearTimeout);timers=[]};
 var follow=function(e){
  stop();
  var x=e.clientX,y=e.clientY;
  if(frame)return;
  frame=requestAnimationFrame(function(){
   frame=0;
   var m=svg.getScreenCTM();if(!m)return;
   var p=new DOMPoint(x,y).matrixTransform(m.inverse());
   glow.setAttribute("cx",p.x);glow.setAttribute("cy",p.y);
   svg.classList.add("lit");
   read(p.y<162?0:p.y<243?1:2);
  });
 };
 svg.addEventListener("pointermove",follow);
 svg.addEventListener("pointerdown",follow);
 svg.addEventListener("pointerleave",function(){cancelAnimationFrame(frame);frame=0;rest()});
 /* One read-through on arrival, the first time the drawing is on screen */
 if(!still.matches&&!document.documentElement.classList.contains("seen")&&"IntersectionObserver" in window){
  var io=new IntersectionObserver(function(en){
   if(!en[0].isIntersecting)return;
   io.disconnect();
   [0,1,2].forEach(function(i){timers.push(setTimeout(function(){read(i)},950+i*480))});
   timers.push(setTimeout(rest,950+3*480+200));
  },{threshold:.6});
  io.observe(svg);
 }
}

/* Scope check: highlight slides to the chosen answer */
var form=document.getElementById("fit");
if(form){
 var sets=[].slice.call(form.querySelectorAll("fieldset"));
 sets.forEach(function(f){var s=document.createElement("span");s.className="pick";s.setAttribute("aria-hidden","true");f.appendChild(s)});
 /* Where the highlight sits before it is moved. Browsers disagree on offsetTop inside a fieldset, so measure it. */
 var home=function(s){
  var was=s.style.transform;
  s.style.transition="none";s.style.transform="none";
  var top=s.getBoundingClientRect().top;
  s.style.transform=was;void s.offsetWidth;s.style.transition="";
  return top;
 };
 var place=function(f,jump){
  var r=f.querySelector("input:checked"),s=f.querySelector(".pick");
  if(!r){s.classList.remove("set");return}
  var l=r.closest("label");
  s.classList.toggle("jump",jump||!s.classList.contains("set"));
  s.style.height=l.offsetHeight+"px";
  s.style.transform="translateY("+(l.getBoundingClientRect().top-home(s))+"px)";
  s.classList.add("set");
 };
 var all=function(){sets.forEach(function(f){place(f,true)})};
 form.addEventListener("change",function(e){place(e.target.closest("fieldset"))});
 addEventListener("resize",all);addEventListener("pageshow",all);all();
}
})();
