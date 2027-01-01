var We=globalThis,Ye=We.ShadowRoot&&(We.ShadyCSS===void 0||We.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,wt=Symbol(),yi=new WeakMap,Oe=class{constructor(i,t,n){if(this._$cssResult$=!0,n!==wt)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=i,this.t=t}get styleSheet(){let i=this.o,t=this.t;if(Ye&&i===void 0){let n=t!==void 0&&t.length===1;n&&(i=yi.get(t)),i===void 0&&((this.o=i=new CSSStyleSheet).replaceSync(this.cssText),n&&yi.set(t,i))}return i}toString(){return this.cssText}},wi=e=>new Oe(typeof e=="string"?e:e+"",void 0,wt),F=(e,...i)=>{let t=e.length===1?e[0]:i.reduce((n,r,s)=>n+(o=>{if(o._$cssResult$===!0)return o.cssText;if(typeof o=="number")return o;throw Error("Value passed to 'css' function must be a 'css' function result: "+o+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(r)+e[s+1],e[0]);return new Oe(t,e,wt)},_i=(e,i)=>{if(Ye)e.adoptedStyleSheets=i.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(let t of i){let n=document.createElement("style"),r=We.litNonce;r!==void 0&&n.setAttribute("nonce",r),n.textContent=t.cssText,e.appendChild(n)}},_t=Ye?e=>e:e=>e instanceof CSSStyleSheet?(i=>{let t="";for(let n of i.cssRules)t+=n.cssText;return wi(t)})(e):e;var{is:hr,defineProperty:pr,getOwnPropertyDescriptor:fr,getOwnPropertyNames:mr,getOwnPropertySymbols:gr,getPrototypeOf:vr}=Object,je=globalThis,bi=je.trustedTypes,yr=bi?bi.emptyScript:"",wr=je.reactiveElementPolyfillSupport,Le=(e,i)=>e,bt={toAttribute(e,i){switch(i){case Boolean:e=e?yr:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,i){let t=e;switch(i){case Boolean:t=e!==null;break;case Number:t=e===null?null:Number(e);break;case Object:case Array:try{t=JSON.parse(e)}catch{t=null}}return t}},ki=(e,i)=>!hr(e,i),$i={attribute:!0,type:String,converter:bt,reflect:!1,useDefault:!1,hasChanged:ki};Symbol.metadata??=Symbol("metadata"),je.litPropertyMetadata??=new WeakMap;var G=class extends HTMLElement{static addInitializer(i){this._$Ei(),(this.l??=[]).push(i)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(i,t=$i){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(i)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(i,t),!t.noAccessor){let n=Symbol(),r=this.getPropertyDescriptor(i,n,t);r!==void 0&&pr(this.prototype,i,r)}}static getPropertyDescriptor(i,t,n){let{get:r,set:s}=fr(this.prototype,i)??{get(){return this[t]},set(o){this[t]=o}};return{get:r,set(o){let a=r?.call(this);s?.call(this,o),this.requestUpdate(i,a,n)},configurable:!0,enumerable:!0}}static getPropertyOptions(i){return this.elementProperties.get(i)??$i}static _$Ei(){if(this.hasOwnProperty(Le("elementProperties")))return;let i=vr(this);i.finalize(),i.l!==void 0&&(this.l=[...i.l]),this.elementProperties=new Map(i.elementProperties)}static finalize(){if(this.hasOwnProperty(Le("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(Le("properties"))){let t=this.properties,n=[...mr(t),...gr(t)];for(let r of n)this.createProperty(r,t[r])}let i=this[Symbol.metadata];if(i!==null){let t=litPropertyMetadata.get(i);if(t!==void 0)for(let[n,r]of t)this.elementProperties.set(n,r)}this._$Eh=new Map;for(let[t,n]of this.elementProperties){let r=this._$Eu(t,n);r!==void 0&&this._$Eh.set(r,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(i){let t=[];if(Array.isArray(i)){let n=new Set(i.flat(1/0).reverse());for(let r of n)t.unshift(_t(r))}else i!==void 0&&t.push(_t(i));return t}static _$Eu(i,t){let n=t.attribute;return n===!1?void 0:typeof n=="string"?n:typeof i=="string"?i.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(i=>this.enableUpdating=i),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(i=>i(this))}addController(i){(this._$EO??=new Set).add(i),this.renderRoot!==void 0&&this.isConnected&&i.hostConnected?.()}removeController(i){this._$EO?.delete(i)}_$E_(){let i=new Map,t=this.constructor.elementProperties;for(let n of t.keys())this.hasOwnProperty(n)&&(i.set(n,this[n]),delete this[n]);i.size>0&&(this._$Ep=i)}createRenderRoot(){let i=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return _i(i,this.constructor.elementStyles),i}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(i=>i.hostConnected?.())}enableUpdating(i){}disconnectedCallback(){this._$EO?.forEach(i=>i.hostDisconnected?.())}attributeChangedCallback(i,t,n){this._$AK(i,n)}_$ET(i,t){let n=this.constructor.elementProperties.get(i),r=this.constructor._$Eu(i,n);if(r!==void 0&&n.reflect===!0){let s=(n.converter?.toAttribute!==void 0?n.converter:bt).toAttribute(t,n.type);this._$Em=i,s==null?this.removeAttribute(r):this.setAttribute(r,s),this._$Em=null}}_$AK(i,t){let n=this.constructor,r=n._$Eh.get(i);if(r!==void 0&&this._$Em!==r){let s=n.getPropertyOptions(r),o=typeof s.converter=="function"?{fromAttribute:s.converter}:s.converter?.fromAttribute!==void 0?s.converter:bt;this._$Em=r;let a=o.fromAttribute(t,s.type);this[r]=a??this._$Ej?.get(r)??a,this._$Em=null}}requestUpdate(i,t,n,r=!1,s){if(i!==void 0){let o=this.constructor;if(r===!1&&(s=this[i]),n??=o.getPropertyOptions(i),!((n.hasChanged??ki)(s,t)||n.useDefault&&n.reflect&&s===this._$Ej?.get(i)&&!this.hasAttribute(o._$Eu(i,n))))return;this.C(i,t,n)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(i,t,{useDefault:n,reflect:r,wrapped:s},o){n&&!(this._$Ej??=new Map).has(i)&&(this._$Ej.set(i,o??t??this[i]),s!==!0||o!==void 0)||(this._$AL.has(i)||(this.hasUpdated||n||(t=void 0),this._$AL.set(i,t)),r===!0&&this._$Em!==i&&(this._$Eq??=new Set).add(i))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}let i=this.scheduleUpdate();return i!=null&&await i,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[r,s]of this._$Ep)this[r]=s;this._$Ep=void 0}let n=this.constructor.elementProperties;if(n.size>0)for(let[r,s]of n){let{wrapped:o}=s,a=this[r];o!==!0||this._$AL.has(r)||a===void 0||this.C(r,void 0,s,a)}}let i=!1,t=this._$AL;try{i=this.shouldUpdate(t),i?(this.willUpdate(t),this._$EO?.forEach(n=>n.hostUpdate?.()),this.update(t)):this._$EM()}catch(n){throw i=!1,this._$EM(),n}i&&this._$AE(t)}willUpdate(i){}_$AE(i){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(i)),this.updated(i)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(i){return!0}update(i){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(i){}firstUpdated(i){}};G.elementStyles=[],G.shadowRootOptions={mode:"open"},G[Le("elementProperties")]=new Map,G[Le("finalized")]=new Map,wr?.({ReactiveElement:G}),(je.reactiveElementVersions??=[]).push("2.1.2");var kt=globalThis,Ai=e=>e,Ge=kt.trustedTypes,Si=Ge?Ge.createPolicy("lit-html",{createHTML:e=>e}):void 0,At="$lit$",V=`lit$${Math.random().toFixed(9).slice(2)}$`,St="?"+V,_r=`<${St}>`,ne=document,Pe=()=>ne.createComment(""),Re=e=>e===null||typeof e!="object"&&typeof e!="function",Tt=Array.isArray,Oi=e=>Tt(e)||typeof e?.[Symbol.iterator]=="function",$t=`[ 	
\f\r]`,Ie=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,Ti=/-->/g,xi=/>/g,te=RegExp(`>|${$t}(?:([^\\s"'>=/]+)(${$t}*=${$t}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Ei=/'/g,Ci=/"/g,Li=/^(?:script|style|textarea|title)$/i,xt=e=>(i,...t)=>({_$litType$:e,strings:i,values:t}),d=xt(1),Ii=xt(2),Wa=xt(3),B=Symbol.for("lit-noChange"),h=Symbol.for("lit-nothing"),Ni=new WeakMap,ie=ne.createTreeWalker(ne,129);function Pi(e,i){if(!Tt(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return Si!==void 0?Si.createHTML(i):i}var Ri=(e,i)=>{let t=e.length-1,n=[],r,s=i===2?"<svg>":i===3?"<math>":"",o=Ie;for(let a=0;a<t;a++){let l=e[a],c,u,p=-1,f=0;for(;f<l.length&&(o.lastIndex=f,u=o.exec(l),u!==null);)f=o.lastIndex,o===Ie?u[1]==="!--"?o=Ti:u[1]!==void 0?o=xi:u[2]!==void 0?(Li.test(u[2])&&(r=RegExp("</"+u[2],"g")),o=te):u[3]!==void 0&&(o=te):o===te?u[0]===">"?(o=r??Ie,p=-1):u[1]===void 0?p=-2:(p=o.lastIndex-u[2].length,c=u[1],o=u[3]===void 0?te:u[3]==='"'?Ci:Ei):o===Ci||o===Ei?o=te:o===Ti||o===xi?o=Ie:(o=te,r=void 0);let v=o===te&&e[a+1].startsWith("/>")?" ":"";s+=o===Ie?l+_r:p>=0?(n.push(c),l.slice(0,p)+At+l.slice(p)+V+v):l+V+(p===-2?a:v)}return[Pi(e,s+(e[t]||"<?>")+(i===2?"</svg>":i===3?"</math>":"")),n]},Me=class e{constructor({strings:i,_$litType$:t},n){let r;this.parts=[];let s=0,o=0,a=i.length-1,l=this.parts,[c,u]=Ri(i,t);if(this.el=e.createElement(c,n),ie.currentNode=this.el.content,t===2||t===3){let p=this.el.content.firstChild;p.replaceWith(...p.childNodes)}for(;(r=ie.nextNode())!==null&&l.length<a;){if(r.nodeType===1){if(r.hasAttributes())for(let p of r.getAttributeNames())if(p.endsWith(At)){let f=u[o++],v=r.getAttribute(p).split(V),y=/([.?@])?(.*)/.exec(f);l.push({type:1,index:s,name:y[2],strings:v,ctor:y[1]==="."?Ze:y[1]==="?"?Qe:y[1]==="@"?Je:se}),r.removeAttribute(p)}else p.startsWith(V)&&(l.push({type:6,index:s}),r.removeAttribute(p));if(Li.test(r.tagName)){let p=r.textContent.split(V),f=p.length-1;if(f>0){r.textContent=Ge?Ge.emptyScript:"";for(let v=0;v<f;v++)r.append(p[v],Pe()),ie.nextNode(),l.push({type:2,index:++s});r.append(p[f],Pe())}}}else if(r.nodeType===8)if(r.data===St)l.push({type:2,index:s});else{let p=-1;for(;(p=r.data.indexOf(V,p+1))!==-1;)l.push({type:7,index:s}),p+=V.length-1}s++}}static createElement(i,t){let n=ne.createElement("template");return n.innerHTML=i,n}};function re(e,i,t=e,n){if(i===B)return i;let r=n!==void 0?t._$Co?.[n]:t._$Cl,s=Re(i)?void 0:i._$litDirective$;return r?.constructor!==s&&(r?._$AO?.(!1),s===void 0?r=void 0:(r=new s(e),r._$AT(e,t,n)),n!==void 0?(t._$Co??=[])[n]=r:t._$Cl=r),r!==void 0&&(i=re(e,r._$AS(e,i.values),r,n)),i}var Ve=class{constructor(i,t){this._$AV=[],this._$AN=void 0,this._$AD=i,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(i){let{el:{content:t},parts:n}=this._$AD,r=(i?.creationScope??ne).importNode(t,!0);ie.currentNode=r;let s=ie.nextNode(),o=0,a=0,l=n[0];for(;l!==void 0;){if(o===l.index){let c;l.type===2?c=new ve(s,s.nextSibling,this,i):l.type===1?c=new l.ctor(s,l.name,l.strings,this,i):l.type===6&&(c=new Xe(s,this,i)),this._$AV.push(c),l=n[++a]}o!==l?.index&&(s=ie.nextNode(),o++)}return ie.currentNode=ne,r}p(i){let t=0;for(let n of this._$AV)n!==void 0&&(n.strings!==void 0?(n._$AI(i,n,t),t+=n.strings.length-2):n._$AI(i[t])),t++}},ve=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(i,t,n,r){this.type=2,this._$AH=h,this._$AN=void 0,this._$AA=i,this._$AB=t,this._$AM=n,this.options=r,this._$Cv=r?.isConnected??!0}get parentNode(){let i=this._$AA.parentNode,t=this._$AM;return t!==void 0&&i?.nodeType===11&&(i=t.parentNode),i}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(i,t=this){i=re(this,i,t),Re(i)?i===h||i==null||i===""?(this._$AH!==h&&this._$AR(),this._$AH=h):i!==this._$AH&&i!==B&&this._(i):i._$litType$!==void 0?this.$(i):i.nodeType!==void 0?this.T(i):Oi(i)?this.k(i):this._(i)}O(i){return this._$AA.parentNode.insertBefore(i,this._$AB)}T(i){this._$AH!==i&&(this._$AR(),this._$AH=this.O(i))}_(i){this._$AH!==h&&Re(this._$AH)?this._$AA.nextSibling.data=i:this.T(ne.createTextNode(i)),this._$AH=i}$(i){let{values:t,_$litType$:n}=i,r=typeof n=="number"?this._$AC(i):(n.el===void 0&&(n.el=Me.createElement(Pi(n.h,n.h[0]),this.options)),n);if(this._$AH?._$AD===r)this._$AH.p(t);else{let s=new Ve(r,this),o=s.u(this.options);s.p(t),this.T(o),this._$AH=s}}_$AC(i){let t=Ni.get(i.strings);return t===void 0&&Ni.set(i.strings,t=new Me(i)),t}k(i){Tt(this._$AH)||(this._$AH=[],this._$AR());let t=this._$AH,n,r=0;for(let s of i)r===t.length?t.push(n=new e(this.O(Pe()),this.O(Pe()),this,this.options)):n=t[r],n._$AI(s),r++;r<t.length&&(this._$AR(n&&n._$AB.nextSibling,r),t.length=r)}_$AR(i=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);i!==this._$AB;){let n=Ai(i).nextSibling;Ai(i).remove(),i=n}}setConnected(i){this._$AM===void 0&&(this._$Cv=i,this._$AP?.(i))}},se=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(i,t,n,r,s){this.type=1,this._$AH=h,this._$AN=void 0,this.element=i,this.name=t,this._$AM=r,this.options=s,n.length>2||n[0]!==""||n[1]!==""?(this._$AH=Array(n.length-1).fill(new String),this.strings=n):this._$AH=h}_$AI(i,t=this,n,r){let s=this.strings,o=!1;if(s===void 0)i=re(this,i,t,0),o=!Re(i)||i!==this._$AH&&i!==B,o&&(this._$AH=i);else{let a=i,l,c;for(i=s[0],l=0;l<s.length-1;l++)c=re(this,a[n+l],t,l),c===B&&(c=this._$AH[l]),o||=!Re(c)||c!==this._$AH[l],c===h?i=h:i!==h&&(i+=(c??"")+s[l+1]),this._$AH[l]=c}o&&!r&&this.j(i)}j(i){i===h?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,i??"")}},Ze=class extends se{constructor(){super(...arguments),this.type=3}j(i){this.element[this.name]=i===h?void 0:i}},Qe=class extends se{constructor(){super(...arguments),this.type=4}j(i){this.element.toggleAttribute(this.name,!!i&&i!==h)}},Je=class extends se{constructor(i,t,n,r,s){super(i,t,n,r,s),this.type=5}_$AI(i,t=this){if((i=re(this,i,t,0)??h)===B)return;let n=this._$AH,r=i===h&&n!==h||i.capture!==n.capture||i.once!==n.once||i.passive!==n.passive,s=i!==h&&(n===h||r);r&&this.element.removeEventListener(this.name,this,n),s&&this.element.addEventListener(this.name,this,i),this._$AH=i}handleEvent(i){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,i):this._$AH.handleEvent(i)}},Xe=class{constructor(i,t,n){this.element=i,this.type=6,this._$AN=void 0,this._$AM=t,this.options=n}get _$AU(){return this._$AM._$AU}_$AI(i){re(this,i)}},Mi={M:At,P:V,A:St,C:1,L:Ri,R:Ve,D:Oi,V:re,I:ve,H:se,N:Qe,U:Je,B:Ze,F:Xe},br=kt.litHtmlPolyfillSupport;br?.(Me,ve),(kt.litHtmlVersions??=[]).push("3.3.3");var Fi=(e,i,t)=>{let n=t?.renderBefore??i,r=n._$litPart$;if(r===void 0){let s=t?.renderBefore??null;n._$litPart$=r=new ve(i.insertBefore(Pe(),s),s,void 0,t??{})}return r._$AI(e),r};var Et=globalThis,I=class extends G{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let i=super.createRenderRoot();return this.renderOptions.renderBefore??=i.firstChild,i}update(i){let t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(i),this._$Do=Fi(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return B}};I._$litElement$=!0,I.finalized=!0,Et.litElementHydrateSupport?.({LitElement:I});var $r=Et.litElementPolyfillSupport;$r?.({LitElement:I});(Et.litElementVersions??=[]).push("4.2.2");var $=Symbol("NOT_RESOLVED");function N(e,i){return{tagName:e,nodeKind:"scalar",implicit:i.implicit??!1,matchByTagPrefix:i.matchByTagPrefix??!1,implicitFirstChars:i.implicitFirstChars??null,resolve:i.resolve,checkPattern:i.checkPattern??(t=>i.resolve(t,!1,e)!==$),identify:i.identify,represent:i.represent??(t=>String(t)),representTagName:i.representTagName??(()=>e)}}function Yt(e,i){let t=i.finalize===void 0;return{tagName:e,nodeKind:"sequence",implicit:!1,matchByTagPrefix:i.matchByTagPrefix??!1,create:i.create,addItem:i.addItem,finalize:i.finalize??(n=>n),carrierIsResult:t,identify:i.identify,represent:i.represent??(n=>n),representTagName:i.representTagName??(()=>e)}}function st(e,i){let t=i.finalize===void 0;return{tagName:e,nodeKind:"mapping",implicit:!1,matchByTagPrefix:i.matchByTagPrefix??!1,create:i.create,addPair:i.addPair,has:i.has,keys:i.keys,get:i.get,finalize:i.finalize??(n=>n),carrierIsResult:t,identify:i.identify,represent:i.represent??(n=>n),representTagName:i.representTagName??(()=>e)}}var kr=N("tag:yaml.org,2002:str",{resolve:e=>e,identify:e=>typeof e=="string"}),Ar=["","~","null","Null","NULL"],Sr=N("tag:yaml.org,2002:null",{implicit:!0,implicitFirstChars:["","~","n","N"],resolve:e=>Ar.indexOf(e)!==-1?null:$,identify:e=>e===null,represent:()=>"null"}),Tr=N("tag:yaml.org,2002:null",{implicit:!0,implicitFirstChars:["n"],resolve:(e,i)=>e==="null"||i&&e===""?null:$,identify:e=>e===null,represent:()=>"null"}),xr=["","~","null","Null","NULL"],Er=N("tag:yaml.org,2002:null",{implicit:!0,implicitFirstChars:["","~","n","N"],resolve:e=>xr.indexOf(e)!==-1?null:$,identify:e=>e===null,represent:()=>"null"}),Cr=["true","True","TRUE"],Nr=["false","False","FALSE"],Or=N("tag:yaml.org,2002:bool",{implicit:!0,implicitFirstChars:["t","T","f","F"],resolve:e=>Cr.indexOf(e)!==-1?!0:Nr.indexOf(e)!==-1?!1:$,identify:e=>Object.prototype.toString.call(e)==="[object Boolean]",represent:e=>e?"true":"false"}),Lr=["true"],Ir=["false"],Pr=N("tag:yaml.org,2002:bool",{implicit:!0,implicitFirstChars:["t","f"],resolve:e=>Lr.indexOf(e)!==-1?!0:Ir.indexOf(e)!==-1?!1:$,identify:e=>Object.prototype.toString.call(e)==="[object Boolean]",represent:e=>e?"true":"false"}),Rr=["true","True","TRUE","y","Y","yes","Yes","YES","on","On","ON"],Mr=["false","False","FALSE","n","N","no","No","NO","off","Off","OFF"],Fr=N("tag:yaml.org,2002:bool",{implicit:!0,implicitFirstChars:["y","Y","n","N","t","T","f","F","o","O"],resolve:e=>Rr.indexOf(e)!==-1?!0:Mr.indexOf(e)!==-1?!1:$,identify:e=>Object.prototype.toString.call(e)==="[object Boolean]",represent:e=>e?"true":"false"}),Dr=new RegExp("^(?:0o[0-7]+|0x[0-9a-fA-F]+|[-+]?[0-9]+)$"),Ur=new RegExp("^(?:[-+]?0b[0-1]+|[-+]?0o[0-7]+|[-+]?0x[0-9a-fA-F]+|[-+]?[0-9]+)$");function Br(e){let i=e,t=1;return(i[0]==="-"||i[0]==="+")&&(i[0]==="-"&&(t=-1),i=i.slice(1)),i.startsWith("0b")?t*parseInt(i.slice(2),2):i.startsWith("0o")?t*parseInt(i.slice(2),8):i.startsWith("0x")?t*parseInt(i.slice(2),16):t*parseInt(i,10)}function tn(e){return Dr.test(e)}function zr(e,i){if(i){if(!Ur.test(e))return $}else if(!tn(e))return $;let t=Br(e);return Number.isFinite(t)?t:$}var nn=N("tag:yaml.org,2002:int",{implicit:!0,implicitFirstChars:["-","+",..."0123456789"],resolve:zr,checkPattern:tn,identify:e=>Number.isInteger(e)&&!Object.is(e,-0)&&e.toString(10).indexOf("e")<0,represent:e=>e.toString(10)}),qr=new RegExp("^-?(?:0|[1-9][0-9]*)$"),Hr=new RegExp("^(?:[-+]?0b[0-1]+|[-+]?0o[0-7]+|[-+]?0x[0-9a-fA-F]+|[-+]?[0-9]+)$");function Kr(e){let i=e,t=1;return(i[0]==="-"||i[0]==="+")&&(i[0]==="-"&&(t=-1),i=i.slice(1)),i.startsWith("0b")?t*parseInt(i.slice(2),2):i.startsWith("0o")?t*parseInt(i.slice(2),8):i.startsWith("0x")?t*parseInt(i.slice(2),16):t*parseInt(i,10)}function rn(e){return qr.test(e)}function Wr(e,i){if(i){if(!Hr.test(e))return $}else if(!rn(e))return $;let t=Kr(e);return Number.isFinite(t)?t:$}var Yr=N("tag:yaml.org,2002:int",{implicit:!0,implicitFirstChars:["-",..."0123456789"],resolve:Wr,checkPattern:rn,identify:e=>Number.isInteger(e)&&!Object.is(e,-0)&&e.toString(10).indexOf("e")<0,represent:e=>e.toString(10)}),jr=new RegExp("^(?:[-+]?0b[0-1_]+|[-+]?0[0-7_]+|[-+]?0x[0-9a-fA-F_]+|[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+|[-+]?(?:0|[1-9][0-9_]*))$");function Gr(e){let i=e.replace(/_/g,""),t=1;if((i[0]==="-"||i[0]==="+")&&(i[0]==="-"&&(t=-1),i=i.slice(1)),i.startsWith("0b"))return t*parseInt(i.slice(2),2);if(i.startsWith("0x"))return t*parseInt(i.slice(2),16);if(i.includes(":")){let n=0;for(let r of i.split(":"))n=n*60+Number(r);return t*n}return i!=="0"&&i[0]==="0"?t*parseInt(i,8):t*parseInt(i,10)}function sn(e){return jr.test(e)}function Vr(e){if(!sn(e))return $;let i=Gr(e);return Number.isFinite(i)?i:$}var Mt=N("tag:yaml.org,2002:int",{implicit:!0,implicitFirstChars:["-","+",..."0123456789"],resolve:Vr,checkPattern:sn,identify:e=>Number.isInteger(e)&&!Object.is(e,-0)&&e.toString(10).indexOf("e")<0,represent:e=>e.toString(10)}),Zr=new RegExp("^(?:[-+]?[0-9]+(?:\\.[0-9]*)?(?:[eE][-+]?[0-9]+)?|[-+]?\\.[0-9]+(?:[eE][-+]?[0-9]+)?|[-+]?\\.(?:inf|Inf|INF)|\\.(?:nan|NaN|NAN))$"),Qr=new RegExp("^(?:[-+]?\\.(?:inf|Inf|INF)|\\.(?:nan|NaN|NAN))$");function on(e){return Zr.test(e)}function Jr(e){if(!on(e))return $;let i=e.toLowerCase(),t=i[0]==="-"?-1:1;if("+-".includes(i[0])&&(i=i.slice(1)),i===".inf")return t===1?Number.POSITIVE_INFINITY:Number.NEGATIVE_INFINITY;if(i===".nan")return NaN;let n=t*parseFloat(i);return Number.isFinite(n)||Qr.test(e)?n:$}function Xr(e){if(isNaN(e))return".nan";if(e===Number.POSITIVE_INFINITY)return".inf";if(e===Number.NEGATIVE_INFINITY)return"-.inf";if(Object.is(e,-0))return"-0.0";let i=e.toString(10);return/^[-+]?[0-9]+e/.test(i)?i.replace("e",".e"):i}var an=N("tag:yaml.org,2002:float",{implicit:!0,implicitFirstChars:["-","+",".",..."0123456789"],resolve:Jr,checkPattern:on,identify:e=>typeof e=="number"&&(!Number.isInteger(e)||Object.is(e,-0)||e.toString(10).indexOf("e")>=0),represent:Xr}),es=new RegExp("^-?(?:0|[1-9][0-9]*)(?:\\.[0-9]*)?(?:[eE][-+]?[0-9]+)?$"),ts=new RegExp("^(?:[-+]?[0-9]+(?:\\.[0-9]*)?(?:[eE][-+]?[0-9]+)?|[-+]?\\.[0-9]+(?:[eE][-+]?[0-9]+)?|[-+]?\\.(?:inf|Inf|INF)|\\.(?:nan|NaN|NAN))$");function ln(e){return es.test(e)}function is(e,i){if(i){if(!ts.test(e))return $;let n=e.toLowerCase(),r=n[0]==="-"?-1:1;if("+-".includes(n[0])&&(n=n.slice(1)),n===".inf")return r===1?Number.POSITIVE_INFINITY:Number.NEGATIVE_INFINITY;if(n===".nan")return NaN;let s=r*parseFloat(n);return Number.isFinite(s)?s:$}if(!ln(e))return $;let t=Number(e);return Number.isFinite(t)?t:$}function ns(e){if(isNaN(e))return".nan";if(e===Number.POSITIVE_INFINITY)return".inf";if(e===Number.NEGATIVE_INFINITY)return"-.inf";if(Object.is(e,-0))return"-0.0";let i=e.toString(10);return/^[-+]?[0-9]+e/.test(i)?i.replace("e",".e"):i}var rs=N("tag:yaml.org,2002:float",{implicit:!0,implicitFirstChars:["-",..."0123456789"],resolve:is,checkPattern:ln,identify:e=>typeof e=="number"&&(!Number.isInteger(e)||Object.is(e,-0)||e.toString(10).indexOf("e")>=0),represent:ns}),ss=new RegExp("^(?:[-+]?(?:(?:[0-9][0-9_]*)?\\.[0-9_]*)(?:[eE][-+][0-9]+)?|[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+\\.[0-9_]*|[-+]?\\.(?:inf|Inf|INF)|\\.(?:nan|NaN|NAN))$"),os=new RegExp("^(?:[-+]?\\.(?:inf|Inf|INF)|\\.(?:nan|NaN|NAN))$");function cn(e){return ss.test(e)}function as(e){if(!cn(e))return $;let i=e.toLowerCase().replace(/_/g,""),t=i[0]==="-"?-1:1;if("+-".includes(i[0])&&(i=i.slice(1)),i===".inf")return t===1?Number.POSITIVE_INFINITY:Number.NEGATIVE_INFINITY;if(i===".nan")return NaN;let n=0;if(i.includes(":")){for(let r of i.split(":"))n=n*60+Number(r);n*=t}else n=t*parseFloat(i);return Number.isFinite(n)||os.test(e)?n:$}function ls(e){if(isNaN(e))return".nan";if(e===Number.POSITIVE_INFINITY)return".inf";if(e===Number.NEGATIVE_INFINITY)return"-.inf";if(Object.is(e,-0))return"-0.0";let i=e.toString(10);return/^[-+]?[0-9]+e/.test(i)?i.replace("e",".e"):i}var Ft=N("tag:yaml.org,2002:float",{implicit:!0,implicitFirstChars:["-","+",".",..."0123456789"],resolve:as,checkPattern:cn,identify:e=>typeof e=="number"&&(!Number.isInteger(e)||Object.is(e,-0)||e.toString(10).indexOf("e")>=0),represent:ls}),cs=N("tag:yaml.org,2002:merge",{implicit:!0,implicitFirstChars:["<"],resolve:(e,i)=>e==="<<"||i&&e===""?"<<":$,identify:()=>!1}),ds=/^[A-Za-z0-9+/]*={0,2}$/;function us(e){let i=e.replace(/\s/g,"");if(i.length%4!==0||!ds.test(i))return $;let t=atob(i),n=new Uint8Array(t.length);for(let r=0;r<t.length;r++)n[r]=t.charCodeAt(r);return n}function hs(e){let i="";for(let t=0;t<e.length;t++)i+=String.fromCharCode(e[t]);return btoa(i)}var ps=N("tag:yaml.org,2002:binary",{resolve:us,identify:e=>Object.prototype.toString.call(e)==="[object Uint8Array]",represent:hs}),dn=new RegExp("^([0-9][0-9][0-9][0-9])-([0-9][0-9])-([0-9][0-9])$"),un=new RegExp("^([0-9][0-9][0-9][0-9])-([0-9][0-9]?)-([0-9][0-9]?)(?:[Tt]|[ \\t]+)([0-9][0-9]?):([0-9][0-9]):([0-9][0-9])(?:\\.([0-9]*))?(?:[ \\t]*(Z|([-+])([0-9][0-9]?)(?::([0-9][0-9]))?))?$");function Di(e,i,t,n=0,r=0,s=0,o=0){let a=new Date(Date.UTC(e,i,t,n,r,s,o));return a.setUTCFullYear(e,i,t),a}function fs(e){return dn.test(e)||un.test(e)}function ms(e){let i=dn.exec(e);if(i===null&&(i=un.exec(e)),i===null)return $;let t=+i[1],n=+i[2]-1,r=+i[3];if(!i[4]){let u=Di(t,n,r);return u.getUTCFullYear()!==t||u.getUTCMonth()!==n||u.getUTCDate()!==r?$:u}let s=+i[4],o=+i[5],a=+i[6],l=0;if(s>23||o>59||a>59)return $;if(i[7]){let u=i[7].slice(0,3);for(;u.length<3;)u+="0";l=+u}let c=Di(t,n,r,s,o,a,l);if(c.getUTCFullYear()!==t||c.getUTCMonth()!==n||c.getUTCDate()!==r)return $;if(i[9]){let u=+i[10],p=+(i[11]||0);if(u>23||p>59)return $;let f=(u*60+p)*6e4;c.setTime(c.getTime()-(i[9]==="-"?-f:f))}return c}var gs=N("tag:yaml.org,2002:timestamp",{implicit:!0,implicitFirstChars:[..."0123456789"],resolve:ms,checkPattern:fs,identify:e=>{if(!(e instanceof Date))return!1;let i=e.getUTCFullYear();return i>=0&&i<=9999},represent:e=>e.toISOString()}),vs=Yt("tag:yaml.org,2002:seq",{create:()=>[],addItem:(e,i)=>{e.push(i)},identify:Array.isArray});function ot(e){if(e===null||typeof e!="object"||Array.isArray(e))return!1;let i=Object.getPrototypeOf(e);return i===null||i===Object.prototype}function Dt(e,i){let t={};for(let n of i)e[n]!==void 0&&(t[n]=e[n]);return t}var ys=Yt("tag:yaml.org,2002:omap",{create:()=>({list:[],seen:new Set}),addItem:(e,i)=>{let t;if(i instanceof Map){if(i.size!==1)return"cannot resolve an ordered map item";t=i.keys().next().value}else if(ot(i)){let n=Object.keys(i);if(n.length!==1)return"cannot resolve an ordered map item";t=n[0]}else return"cannot resolve an ordered map item";return e.seen.has(t)?"duplicate key in ordered map":(e.seen.add(t),e.list.push(i),"")},finalize:e=>e.list,identify:()=>!1}),ws=Yt("tag:yaml.org,2002:pairs",{create:()=>[],addItem:(e,i)=>{if(i instanceof Map)return i.size!==1?"cannot resolve a pairs item":(e.push(i.entries().next().value),"");if(Object.prototype.toString.call(i)!=="[object Object]")return"cannot resolve a pairs item";let t=i,n=Object.keys(t);return n.length!==1?"cannot resolve a pairs item":(e.push([n[0],t[n[0]]]),"")},identify:()=>!1}),_s=st("tag:yaml.org,2002:map",{create:()=>({}),identify:ot,represent:e=>{let i=new Map;for(let t of Object.keys(e))i.set(t,e[t]);return i},addPair:(e,i,t)=>{if(i!==null&&typeof i=="object")return"object-based map does not support complex keys";let n=String(i);return n==="__proto__"?Object.defineProperty(e,n,{value:t,enumerable:!0,configurable:!0,writable:!0}):e[n]=t,""},has:(e,i)=>i!==null&&typeof i=="object"?!1:Object.prototype.hasOwnProperty.call(e,String(i)),keys:e=>Object.keys(e),get:(e,i)=>{let t=String(i);return Object.prototype.hasOwnProperty.call(e,t)?e[t]:null}}),bs=st("tag:yaml.org,2002:set",{create:()=>new Set,identify:e=>e instanceof Set,represent:e=>{let i=new Map;for(let t of e)i.set(t,null);return i},addPair:(e,i,t)=>t!==null?"cannot resolve a set item":(e.add(i),""),has:(e,i)=>e.has(i),keys:e=>e.keys(),get:()=>null});function $s(){return{scalar:Object.create(null),sequence:Object.create(null),mapping:Object.create(null)}}function ks(){return{scalar:[],sequence:[],mapping:[]}}function As(e){let i=[];for(let t of e){let n=i.length;for(let r=0;r<i.length;r++){let s=i[r];if(s.nodeKind===t.nodeKind&&s.tagName===t.tagName&&s.matchByTagPrefix===t.matchByTagPrefix){n=r;break}}i[n]=t}return i}var at=class hn{tags;implicitScalarTags;implicitScalarByFirstChar;implicitScalarAnyFirstChar;defaultScalarTag;defaultSequenceTag;defaultMappingTag;exact;prefix;constructor(i){let t=As(i),n=[],r=$s(),s=ks();for(let u of t){if(u.nodeKind==="scalar"&&u.implicit){if(u.matchByTagPrefix)throw new Error("Implicit scalar tags cannot match by tag prefix");n.push(u)}switch(u.nodeKind){case"scalar":u.matchByTagPrefix?s.scalar.push(u):r.scalar[u.tagName]=u;break;case"sequence":u.matchByTagPrefix?s.sequence.push(u):r.sequence[u.tagName]=u;break;case"mapping":u.matchByTagPrefix?s.mapping.push(u):r.mapping[u.tagName]=u}}let o=n.filter(u=>u.implicitFirstChars===null),a=new Set;for(let u of n)if(u.implicitFirstChars!==null)for(let p of u.implicitFirstChars)a.add(p);let l=new Map;for(let u of a)l.set(u,n.filter(p=>p.implicitFirstChars===null||p.implicitFirstChars.indexOf(u)!==-1));let c=r.scalar["tag:yaml.org,2002:str"];if(!c)throw new Error("schema does not define the default scalar tag (tag:yaml.org,2002:str)");this.tags=t,this.implicitScalarTags=n,this.implicitScalarByFirstChar=l,this.implicitScalarAnyFirstChar=o,this.defaultScalarTag=c,this.defaultSequenceTag=r.sequence["tag:yaml.org,2002:seq"],this.defaultMappingTag=r.mapping["tag:yaml.org,2002:map"],this.exact=r,this.prefix=s}lookupScalarTag(i){let t=this.exact.scalar[i];if(t)return t;for(let n of this.prefix.scalar)if(i.startsWith(n.tagName))return n}lookupSequenceTag(i){let t=this.exact.sequence[i];if(t)return t;for(let n of this.prefix.sequence)if(i.startsWith(n.tagName))return n}lookupMappingTag(i){let t=this.exact.mapping[i];if(t)return t;for(let n of this.prefix.mapping)if(i.startsWith(n.tagName))return n}resolveImplicitScalarTag(i){let t=this.implicitScalarByFirstChar.get(i.charAt(0))??this.implicitScalarAnyFirstChar;for(let r of t){let s=r.resolve(i,!1,r.tagName);if(s!==$)return{value:s,tag:r}}let n=this.defaultScalarTag;return{value:n.resolve(i,!1,n.tagName),tag:n}}checkImplicitScalarTag(i){let t=this.implicitScalarByFirstChar.get(i.charAt(0))??this.implicitScalarAnyFirstChar;for(let n of t)if(n.checkPattern(i))return n;return this.defaultScalarTag}withTags(...i){let t=[];for(let n of i)t=t.concat(n);return new hn([...this.tags,...t])}},jt=new at([kr,vs,_s]),rl=new at([...jt.tags,Tr,Pr,Yr,rs]),Ss=new at([...jt.tags,Sr,Or,nn,an]),Ts=new at([...jt.tags,Er,Fr,Mt,Ft,gs,cs,ps,ys,ws,bs]),xs=Ts.withTags({...Mt,checkPattern:e=>Mt.checkPattern(e)||nn.checkPattern(e)},{...Ft,checkPattern:e=>Ft.checkPattern(e)||an.checkPattern(e)}),sl=st("tag:yaml.org,2002:map",{create:()=>new Map,addPair:(e,i,t)=>(e.set(i,t),""),has:(e,i)=>e.has(i),keys:e=>e.keys(),get:(e,i)=>e.get(i),identify:e=>e instanceof Map||ot(e),represent:e=>{if(e instanceof Map)return e;let i=new Map,t=e;for(let n of Object.keys(t))i.set(n,t[n]);return i}}),Es=20,Ui=256;function Bi(e){if(Array.isArray(e)){let i="";for(let t=0;t<e.length;t++){if(t===Es||i.length===Ui)return i+"...";let n=e[t];if(Array.isArray(n))return null;t>0&&(i+=",");let r=Ui-i.length;if(n==null)n="";else if(typeof n=="object"){let o=Object.prototype.toString.call(n);o==="[object Object]"?n="[object Object]":o==="[object Uint8Array]"&&(n="[Binary]")}let s=String(n);if(s.length>r)return i+s.slice(0,r)+"...";i+=s}return i}if(typeof e=="object"&&e!==null){let i=Object.prototype.toString.call(e);if(i==="[object Object]")return"[object Object]";if(i==="[object Uint8Array]")return null}return String(e)}var ol=st("tag:yaml.org,2002:map",{create:()=>({}),identify:ot,represent:e=>{let i=new Map;for(let t of Object.keys(e))i.set(t,e[t]);return i},addPair:(e,i,t)=>{let n=Bi(i);return n===null?Array.isArray(i)?"nested arrays are not supported inside keys":"binary keys are not supported":(n==="__proto__"?Object.defineProperty(e,n,{value:t,enumerable:!0,configurable:!0,writable:!0}):e[n]=t,"")},has:(e,i)=>{let t=Bi(i);return t!==null&&Object.prototype.hasOwnProperty.call(e,t)},keys:e=>Object.keys(e),get:(e,i)=>{let t=String(i);return Object.prototype.hasOwnProperty.call(e,t)?e[t]:null}}),Cs={maxLength:79,indent:1,linesBefore:3,linesAfter:2};function Ct(e,i,t,n,r){let s="",o="",a=Math.floor(r/2)-1;return n-i>a&&(s=" ... ",i=n-a+s.length),t-n>a&&(o=" ...",t=n+a-o.length),{str:s+e.slice(i,t).replace(/\t/g,"\u2192")+o,pos:n-i+s.length}}function Nt(e,i){return" ".repeat(Math.max(i-e.length,0))+e}function Ns(e,i){if(!e.buffer)return null;let t={...Cs,...i},n=/\r?\n|\r|\0/g,r=[0],s=[],o,a=-1;for(;o=n.exec(e.buffer);)s.push(o.index),r.push(o.index+o[0].length),e.position<=o.index&&a<0&&(a=r.length-2);a<0&&(a=r.length-1);let l="",c=Math.min(e.line+t.linesAfter,s.length).toString().length,u=t.maxLength-(t.indent+c+3);for(let f=1;f<=t.linesBefore&&!(a-f<0);f++){let v=Ct(e.buffer,r[a-f],s[a-f],e.position-(r[a]-r[a-f]),u);l=`${" ".repeat(t.indent)}${Nt((e.line-f+1).toString(),c)} | ${v.str}
${l}`}let p=Ct(e.buffer,r[a],s[a],e.position,u);l+=`${" ".repeat(t.indent)}${Nt((e.line+1).toString(),c)} | ${p.str}
`,l+=`${"-".repeat(t.indent+c+3+p.pos)}^
`;for(let f=1;f<=t.linesAfter&&!(a+f>=s.length);f++){let v=Ct(e.buffer,r[a+f],s[a+f],e.position-(r[a]-r[a+f]),u);l+=`${" ".repeat(t.indent)}${Nt((e.line+f+1).toString(),c)} | ${v.str}
`}return l.replace(/\n$/,"")}function zi(e,i){let t="";return e.mark?(e.mark.name&&(t+=`in "${e.mark.name}" `),t+=`(${e.mark.line+1}:${e.mark.column+1})`,!i&&e.mark.snippet&&(t+=`

${e.mark.snippet}`),`${e.reason} ${t}`):e.reason}var X=class pn extends Error{reason;mark;constructor(i,t){super(),this.name="YAMLException",this.reason=i,this.mark=t,this.message=zi(this,!1),Error.captureStackTrace&&Error.captureStackTrace(this,this.constructor)}toString(i){return`${this.name}: ${zi(this,i)}`}static throwAt(i,t,n,r=""){let s=0,o=0;for(let l=0;l<t;l++){let c=i.charCodeAt(l);c===10?(s++,o=l+1):c===13&&(s++,i.charCodeAt(l+1)===10&&l++,o=l+1)}let a={name:r,buffer:i,position:t,line:s,column:t-o};throw a.snippet=Ns(a),new pn(n,a)}},A={DOCUMENT:1,SEQUENCE:2,MAPPING:3,SCALAR:4,ALIAS:5,POP:6},g={PLAIN:1,SINGLE_QUOTED:2,DOUBLE_QUOTED:3,LITERAL_BLOCK:4,FOLDED_BLOCK:5},R={BLOCK:1,FLOW:2},D={CLIP:1,STRIP:2,KEEP:3},Os=-1;function qi(e){switch(e){case 48:return"\0";case 97:return"\x07";case 98:return"\b";case 116:return"	";case 9:return"	";case 110:return`
`;case 118:return"\v";case 102:return"\f";case 114:return"\r";case 101:return"\x1B";case 32:return" ";case 34:return'"';case 47:return"/";case 92:return"\\";case 78:return"\x85";case 95:return"\xA0";case 76:return"\u2028";case 80:return"\u2029";default:return""}}var fn=new Array(256),mn=new Array(256);for(let e=0;e<256;e++)fn[e]=qi(e)?1:0,mn[e]=qi(e);function Ls(e){return e<=65535?String.fromCharCode(e):String.fromCharCode((e-65536>>10)+55296,(e-65536&1023)+56320)}function Is(e){return e>=48&&e<=57?e-48:(e|32)-97+10}function Ps(e){return e===120?2:e===117?4:8}function tt(e,i,t){let n=0;for(;i<t;){let r=e.charCodeAt(i);if(r===10)n++,i++;else if(r===13)n++,i++,e.charCodeAt(i)===10&&i++;else if(r===32||r===9)i++;else break}return{position:i,breaks:n}}function Gt(e){return e===1?" ":`
`.repeat(e-1)}function Rs(e,i,t){let n="",r=i,s=i,o=i;for(;r<t;){let a=e.charCodeAt(r);if(a===10||a===13){n+=e.slice(s,o);let l=tt(e,r,t);n+=Gt(l.breaks),r=s=o=l.position}else r++,a!==32&&a!==9&&(o=r)}return n+e.slice(s,o)}function Ms(e,i,t){let n="",r=i,s=i,o=i;for(;r<t;){let a=e.charCodeAt(r);if(a===39)n+=e.slice(s,r)+"'",r+=2,s=o=r;else if(a===10||a===13){n+=e.slice(s,o);let l=tt(e,r,t);n+=Gt(l.breaks),r=s=o=l.position}else r++,a!==32&&a!==9&&(o=r)}return n+e.slice(s,t)}function Fs(e,i,t){let n="",r=i,s=i,o=i;for(;r<t;){let a=e.charCodeAt(r);if(a===92){n+=e.slice(s,r),r++;let l=e.charCodeAt(r);if(l===10||l===13){let c=tt(e,r,t);n+=`
`.repeat(c.breaks-1),r=c.position}else if(l<256&&fn[l])n+=mn[l],r++;else{let c=Ps(l),u=0;for(;c>0;c--){r++;let p=Is(e.charCodeAt(r));u=(u<<4)+p}n+=Ls(u),r++}s=o=r}else if(a===10||a===13){n+=e.slice(s,o);let l=tt(e,r,t);n+=Gt(l.breaks),r=s=o=l.position}else r++,a!==32&&a!==9&&(o=r)}return n+e.slice(s,t)}function Hi(e,i,t,n,r,s){let o=n<0?0:n,a=e.slice(i,t).replace(/\r\n?/g,`
`),l=a===""?[]:(a.endsWith(`
`)?a.slice(0,-1):a).split(`
`),c="",u=!1,p=0,f=!1;for(let v of l){let y=0;for(;y<o&&v.charCodeAt(y)===32;)y++;if(n<0||y>=v.length){p++;continue}let w=v.slice(o),T=w.charCodeAt(0);s?T===32||T===9?(f=!0,c+=`
`.repeat(u?1+p:p)):f?(f=!1,c+=`
`.repeat(p+1)):p===0?u&&(c+=" "):c+=`
`.repeat(p):c+=`
`.repeat(u?1+p:p),c+=w,u=!0,p=0}return r===D.KEEP?c+=`
`.repeat(u?1+p:p):r!==D.STRIP&&u&&(c+=`
`),c}function Ds(e,i){if(i.valueStart===Os)return"";let{valueStart:t,valueEnd:n}=i;if(i.fast)return e.slice(t,n);switch(i.style){case g.SINGLE_QUOTED:return Ms(e,t,n);case g.DOUBLE_QUOTED:return Fs(e,t,n);case g.LITERAL_BLOCK:return Hi(e,t,n,i.indent,i.chomping,!1);case g.FOLDED_BLOCK:return Hi(e,t,n,i.indent,i.chomping,!0);default:return Rs(e,t,n)}}var Us=Object.assign(Object.create(null),{"!":"!","!!":"tag:yaml.org,2002:"}),gn="-#;/?:@&=+$_.~*'()",Bs=gn+"!,[]",Ki="0123456789ABCDEF";function W(e){return"%"+Ki[e>>4]+Ki[e&15]}function Ot(e,i){let t=i?gn:Bs,n="";for(let r=0;r<e.length;r++){let s=e.charCodeAt(r);if(s>=48&&s<=57||s>=65&&s<=90||s>=97&&s<=122||t.includes(e[r])){n+=e[r];continue}s>=55296&&s<=56319&&(s=65536+((s&1023)<<10)+(e.charCodeAt(++r)&1023)),s<128?n+=W(s):s<2048?n+=W(192|s>>6)+W(128|s&63):s<65536?n+=W(224|s>>12)+W(128|s>>6&63)+W(128|s&63):n+=W(240|s>>18)+W(128|s>>12&63)+W(128|s>>6&63)+W(128|s&63)}return n}function Lt(e){let i="",t=0;for(;t<e.length;){if(e.charCodeAt(t)!==37){i+=e[t++];continue}let n=parseInt(e.slice(t+1,t+3),16);if(t+=3,n>=192){let r=n<224?1:n<240?2:3;for(n&=(1<<6-r)-1;r-- >0;)n=n<<6|parseInt(e.slice(t+1,t+3),16)&63,t+=3}n<65536?i+=String.fromCharCode(n):(n-=65536,i+=String.fromCharCode(55296|n>>10,56320|n&1023))}return i}function vn(e,i){if(e.startsWith("!<")&&e.endsWith(">"))return Lt(e.slice(2,-1));let t=e.indexOf("!",1),n=t===-1?"!":e.slice(0,t+1);return Lt(i?.[n]??Us[n]??n)+Lt(e.slice(n.length))}function yn(e){let i=e;return i.charCodeAt(0)===33?(i=i.slice(1),`!${Ot(i,!0)}`):i.slice(0,18)==="tag:yaml.org,2002:"?`!!${Ot(i.slice(18),!0)}`:`!<${Ot(i,!1)}>`}var ye=-1,zs="tag:yaml.org,2002:merge",Vt={filename:"",schema:Ss,json:!1,maxTotalMergeKeys:1e4,maxAliases:-1};function qs(e){return"tagStart"in e&&e.tagStart!==ye?e.tagStart:"anchorStart"in e&&e.anchorStart!==ye?e.anchorStart:"valueStart"in e&&e.valueStart!==ye?e.valueStart:"start"in e?e.start:0}function E(e,i){X.throwAt(e.source,e.position,i,e.filename)}function wn(e,i,t,n){try{return t.finalize(n)}catch(r){if(r instanceof X)throw r;X.throwAt(e.source,i,r instanceof Error?r.message:String(r),e.filename)}}function Hs(e,i){let t=Ds(e.source,i),n=i.tagStart===ye?"":e.source.slice(i.tagStart,i.tagEnd),r=e.schema.defaultScalarTag;if(n!==""){if(n==="!")return{value:t,tag:r};let s=vn(n,e.tagHandlers),o=e.schema.lookupScalarTag(s);if(o){let l=o.resolve(t,!0,s);return l===$&&E(e,`cannot resolve a node with !<${s}> explicit tag`),{value:l,tag:o}}let a=e.schema.lookupMappingTag(s)??e.schema.lookupSequenceTag(s);if(a){t!==""&&E(e,`cannot resolve a node with !<${s}> explicit tag`);let l=a.create(s);return{value:a.carrierIsResult?l:wn(e,e.position,a,l),tag:a}}E(e,`unknown scalar tag !<${s}>`)}return i.style===g.PLAIN?e.schema.resolveImplicitScalarTag(t):{value:r.resolve(t,!1,r.tagName),tag:r}}function Wi(e,i,t){let n=i.tagStart===ye?"":e.source.slice(i.tagStart,i.tagEnd);return n===""||n==="!"?t:vn(n,e.tagHandlers)}function _n(e){return e.nodeKind==="mapping"}function Yi(e){e.totalMergeKeys++,e.maxTotalMergeKeys!==-1&&e.totalMergeKeys>e.maxTotalMergeKeys&&E(e,`merge keys exceeded maxTotalMergeKeys (${e.maxTotalMergeKeys})`)}function ji(e,i,t,n){Yi(e);for(let r of n.keys(t)){if(Yi(e),i.tag.has(i.value,r))continue;let s=i.tag.addPair(i.value,r,n.get(t,r));s&&E(e,s),i.overridable??=new Set,i.overridable.add(r)}}function Ks(e,i,t,n){if(e.position=i.keyPosition,_n(n))ji(e,i,t,n);else if(n.nodeKind==="sequence"&&Array.isArray(t)){t.length>100&&E(e,"abnormal merge sequence size");for(let r of t){let s=e.nodeTags.get(r);s||E(e,"cannot merge mappings; the provided source object is unacceptable"),ji(e,i,r,s)}}else E(e,"cannot merge mappings; the provided source object is unacceptable")}function Ws(e,i,t,n,r){if(e.position=i.keyPosition,i.keyIsMerge){Ks(e,i,n,r);return}!e.json&&i.tag.has(i.value,t)&&!i.overridable?.has(t)&&E(e,"duplicated mapping key");let s=i.tag.addPair(i.value,t,n);s&&E(e,s),i.overridable?.delete(t)}function It(e,i,t){let n=e.frames[e.frames.length-1];if(n.kind==="document")n.value=i,n.hasValue=!0;else if(n.kind==="sequence"){_n(t)&&e.nodeTags.set(i,t);let r=n.tag.addItem(n.value,i,n.index++);r&&E(e,r)}else if(n.hasKey){let r=n.key;n.key=void 0,n.hasKey=!1,Ws(e,n,r,i,t)}else n.key=i,n.keyPosition=e.position,n.hasKey=!0,n.keyIsMerge=t.tagName===zs}function Pt(e,i,t,n,r){if(i.anchorStart!==ye){let s={value:t,tag:n,isValueFinal:r};return e.anchors.set(e.source.slice(i.anchorStart,i.anchorEnd),s),s}return null}function Ys(e,i){let t={...Vt,...i,events:e,documents:[],eventIndex:0,position:0,frames:[],anchors:new Map,nodeTags:new Map,tagHandlers:Object.create(null),totalMergeKeys:0,aliasCount:0};for(;t.eventIndex<t.events.length;){let n=t.events[t.eventIndex++];switch(t.position=qs(n),n.type){case A.DOCUMENT:t.anchors=new Map,t.nodeTags=new Map,t.aliasCount=0,t.tagHandlers=Object.create(null);for(let r of n.directives)r.kind==="tag"&&(t.tagHandlers[r.handle]=r.prefix);t.frames.push({kind:"document",position:t.position,value:void 0,hasValue:!1});break;case A.SCALAR:{let{value:r,tag:s}=Hs(t,n);Pt(t,n,r,s,!0),It(t,r,s);break}case A.SEQUENCE:{let r=Wi(t,n,"tag:yaml.org,2002:seq"),s=t.schema.lookupSequenceTag(r);s||E(t,`unknown sequence tag !<${r}>`);let o=s.create(r),a=Pt(t,n,o,s,s.carrierIsResult);t.frames.push({kind:"sequence",position:t.position,value:o,tag:s,anchor:a,index:0});break}case A.MAPPING:{let r=Wi(t,n,"tag:yaml.org,2002:map"),s=t.schema.lookupMappingTag(r);s||E(t,`unknown mapping tag !<${r}>`);let o=s.create(r),a=Pt(t,n,o,s,s.carrierIsResult);t.frames.push({kind:"mapping",position:t.position,value:o,tag:s,anchor:a,key:void 0,keyPosition:t.position,hasKey:!1,keyIsMerge:!1,overridable:null});break}case A.ALIAS:{t.maxAliases!==-1&&++t.aliasCount>t.maxAliases&&E(t,`aliases exceeded maxAliases (${t.maxAliases})`);let r=t.source.slice(n.anchorStart,n.anchorEnd),s=t.anchors.get(r);s||E(t,`unidentified alias "${r}"`),s.isValueFinal||E(t,`recursive alias "${r}" is not supported for tag ${s.tag.tagName} because it uses finalize()`),It(t,s.value,s.tag);break}case A.POP:{let r=t.frames.pop();if(r.kind==="mapping"&&r.hasKey&&(t.position=r.keyPosition,E(t,"incomplete mapping pair in event stream")),r.kind==="document")t.documents.push(r.value);else{let s=r.tag.carrierIsResult?r.value:wn(t,r.position,r.tag,r.value);r.anchor&&(r.anchor.value=s,r.anchor.isValueFinal=!0),It(t,s,r.tag)}break}}}return t.documents}var b=-1,bn=Object.prototype.hasOwnProperty,$e=1,$n=2,kn=3,it=4,js=/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x84\x86-\x9F\uFFFE\uFFFF]|[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?:[^\uD800-\uDBFF]|^)[\uDC00-\uDFFF]/,Gs=/[,\[\]{}]/,An=/^(?:!|!!|![0-9A-Za-z-]+!)$/,Ut=String.raw`(?:%[0-9A-Fa-f]{2}|[0-9A-Za-z\-#;/?:@&=+$,_.!~*'()\[\]])`,Sn=String.raw`(?:%[0-9A-Fa-f]{2}|[0-9A-Za-z\-#;/?:@&=+$.~*'()_])`,Vs=new RegExp(`^(?:${Ut})*$`),Zs=new RegExp(`^(?:${Sn})+$`),Qs=new RegExp(`^(?:!(?:${Ut})*|${Sn}(?:${Ut})*)$`),Zt={filename:"",maxDepth:100};function Js(e,i,t){e.events.push({type:A.DOCUMENT,explicitStart:i,explicitEnd:t,directives:e.directives})}function Tn(e,i,t,n,r,s,o){e.events.push({type:A.SEQUENCE,start:i,anchorStart:t,anchorEnd:n,tagStart:r,tagEnd:s,style:o})}function xn(e,i,t,n,r,s,o){e.events.push({type:A.MAPPING,start:i,anchorStart:t,anchorEnd:n,tagStart:r,tagEnd:s,style:o})}function Gi(e,i){e.events.splice(i.eventsLength,0,{type:A.MAPPING,start:i.position,anchorStart:b,anchorEnd:b,tagStart:b,tagEnd:b,style:R.FLOW})}function Se(e,i,t,n,r,s,o,a,l=D.CLIP,c=-1,u=!1){e.events.push({type:A.SCALAR,valueStart:i,valueEnd:t,anchorStart:n,anchorEnd:r,tagStart:s,tagEnd:o,style:a,chomping:l,indent:c,fast:u})}function Xs(e,i,t){e.events.push({type:A.ALIAS,anchorStart:i,anchorEnd:t})}function we(e){e.events.push({type:A.POP})}function P(e){Se(e,b,b,b,b,b,b,g.PLAIN)}function Vi(){return{anchorStart:b,anchorEnd:b,tagStart:b,tagEnd:b}}function _e(e){return{position:e.position,line:e.line,lineStart:e.lineStart,lineIndent:e.lineIndent,firstTabInLine:e.firstTabInLine,eventsLength:e.events.length}}function be(e,i){e.position=i.position,e.line=i.line,e.lineStart=i.lineStart,e.lineIndent=i.lineIndent,e.firstTabInLine=i.firstTabInLine,e.events.length=i.eventsLength}function m(e,i){X.throwAt(e.input.slice(0,e.length),e.position,i,e.filename)}function x(e){return e===10||e===13}function Te(e){return e===9||e===32}function H(e){return Te(e)||x(e)}function Z(e){return e===0||H(e)}function ae(e){return e===44||e===91||e===93||e===123||e===125}function eo(e){return e>=48&&e<=57?e-48:-1}function to(e){if(e>=48&&e<=57)return e-48;let i=e|32;return i>=97&&i<=102?i-97+10:-1}function io(e){return e===120?2:e===117?4:e===85?8:0}function no(e){return e===48||e===97||e===98||e===116||e===9||e===110||e===118||e===102||e===114||e===101||e===32||e===34||e===47||e===92||e===78||e===95||e===76||e===80}function nt(e){e.input.charCodeAt(e.position)===10?e.position++:(e.position++,e.input.charCodeAt(e.position)===10&&e.position++),e.line++,e.lineStart=e.position,e.lineIndent=0,e.firstTabInLine=-1}function C(e,i){let t=0,n=e.input.charCodeAt(e.position),r=e.position===e.lineStart||H(e.input.charCodeAt(e.position-1));for(;n!==0;){for(;Te(n);)r=!0,n===9&&e.firstTabInLine===-1&&(e.firstTabInLine=e.position),n=e.input.charCodeAt(++e.position);if(i&&r&&n===35)do n=e.input.charCodeAt(++e.position);while(!x(n)&&n!==0);if(!x(n))break;for(nt(e),t++,r=!0,n=e.input.charCodeAt(e.position);n===32;)e.lineIndent++,n=e.input.charCodeAt(++e.position)}return t}function ke(e,i=e.position){let t=e.input.charCodeAt(i);if((t===45||t===46)&&t===e.input.charCodeAt(i+1)&&t===e.input.charCodeAt(i+2)){let n=e.input.charCodeAt(i+3);return n===0||H(n)}return!1}function En(e){e.position===e.lineStart&&e.input.charCodeAt(e.position)===65279&&(e.position++,e.lineStart=e.position)}function Qt(e){if(e.position!==e.lineStart)return!1;if(ke(e))return!0;if(e.input.charCodeAt(e.position)!==65279)return!1;let i=_e(e);En(e),C(e,!0);let t=e.input.charCodeAt(e.position),n=e.position===e.lineStart&&(t===37||t===45&&ke(e));return be(e,i),n}function Zi(e){let i=e.input.charCodeAt(e.position);for(;i!==0&&!x(i);)i=e.input.charCodeAt(++e.position)}function Cn(e,i,t){let n=js.exec(e.input.slice(i,t));n!==null&&(e.position=i+n.index+n[0].length-1,m(e,"the stream contains non-printable characters"))}function ro(e,i,t){if(e.input.charCodeAt(e.position)!==33)return!1;i.tagStart!==b&&m(e,"duplication of a tag property");let n=e.position,r=!1,s=!1,o="!",a=e.input.charCodeAt(++e.position);a===60?(r=!0,a=e.input.charCodeAt(++e.position)):a===33&&(s=!0,o="!!",a=e.input.charCodeAt(++e.position));let l=e.position,c;if(r){for(;a!==0&&a!==62;)a=e.input.charCodeAt(++e.position);a!==62&&m(e,"unexpected end of the stream within a verbatim tag"),c=e.input.slice(l,e.position),e.position++}else{for(;a!==0&&!H(a)&&!(t&&ae(a));)a===33&&(s?m(e,"tag suffix cannot contain exclamation marks"):(o=e.input.slice(l-1,e.position+1),An.test(o)||m(e,"named tag handle cannot contain such characters"),s=!0,l=e.position+1)),a=e.input.charCodeAt(++e.position);c=e.input.slice(l,e.position),Gs.test(c)&&m(e,"tag suffix cannot contain flow indicator characters")}return c&&!(r?Vs.test(c):Zs.test(c))&&m(e,`tag name cannot contain such characters: ${c}`),!r&&o!=="!"&&o!=="!!"&&!bn.call(e.tagHandlers,o)&&m(e,`undeclared tag handle "${o}"`),i.tagStart=n,i.tagEnd=e.position,!0}function so(e,i){if(e.input.charCodeAt(e.position)!==38)return!1;i.anchorStart!==b&&m(e,"duplication of an anchor property"),e.position++;let t=e.position;for(;e.input.charCodeAt(e.position)!==0&&!H(e.input.charCodeAt(e.position))&&!ae(e.input.charCodeAt(e.position));)e.position++;return e.position===t&&m(e,"name of an anchor node must contain at least one character"),i.anchorStart=t,i.anchorEnd=e.position,!0}function oo(e,i){if(e.input.charCodeAt(e.position)!==42)return!1;(i.anchorStart!==b||i.tagStart!==b)&&m(e,"alias node should not have any properties"),e.position++;let t=e.position;for(;e.input.charCodeAt(e.position)!==0&&!H(e.input.charCodeAt(e.position))&&!ae(e.input.charCodeAt(e.position));)e.position++;return e.position===t&&m(e,"name of an alias node must contain at least one character"),Xs(e,t,e.position),!0}function Bt(e,i){C(e,!1),e.lineIndent<i&&m(e,"deficient indentation")}function ao(e,i,t){if(e.input.charCodeAt(e.position)!==39)return!1;e.position++;let n=e.position,r=!0;for(;e.input.charCodeAt(e.position)!==0;){let s=e.input.charCodeAt(e.position);if(s===39){if(e.input.charCodeAt(e.position+1)===39){r=!1,e.position+=2;continue}let o=e.position;return e.position++,Se(e,n,o,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,g.SINGLE_QUOTED,D.CLIP,-1,r),!0}x(s)?(r=!1,Bt(e,i)):e.position===e.lineStart&&ke(e)?m(e,"unexpected end of the document within a single quoted scalar"):s!==9&&s<32?m(e,"expected valid JSON character"):e.position++}m(e,"unexpected end of the stream within a single quoted scalar")}function lo(e,i,t){if(e.input.charCodeAt(e.position)!==34)return!1;e.position++;let n=e.position,r=!0;for(;e.input.charCodeAt(e.position)!==0;){let s=e.input.charCodeAt(e.position);if(s===34){let o=e.position;return e.position++,Se(e,n,o,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,g.DOUBLE_QUOTED,D.CLIP,-1,r),!0}if(s===92){r=!1;let o=e.position,a=e.input.charCodeAt(++e.position);if(x(a))Bt(e,i);else if(no(a))e.position++;else{let l=io(a),c=0;for(l===0&&m(e,"unknown escape sequence");l-- >0;){e.position++;let u=to(e.input.charCodeAt(e.position));u<0&&m(e,"expected hexadecimal character"),c=c*16+u}c>1114111&&(e.position=o,m(e,"expected a valid Unicode code point")),e.position++}}else x(s)?(r=!1,Bt(e,i)):e.position===e.lineStart&&ke(e)?m(e,"unexpected end of the document within a double quoted scalar"):s!==9&&s<32?m(e,"expected valid JSON character"):e.position++}m(e,"unexpected end of the stream within a double quoted scalar")}function co(e,i,t){let n=e.input.charCodeAt(e.position),r=D.CLIP,s=-1,o=!1;if(n!==124&&n!==62)return!1;let a=n===124?g.LITERAL_BLOCK:g.FOLDED_BLOCK;for(e.position++;e.input.charCodeAt(e.position)!==0;){let v=e.input.charCodeAt(e.position),y=eo(v);if(v===43||v===45)r!==D.CLIP&&m(e,"repeat of a chomping mode identifier"),r=v===43?D.KEEP:D.STRIP,e.position++;else if(y>=0)y===0&&m(e,"bad explicit indentation width of a block scalar; it cannot be less than one"),o&&m(e,"repeat of an indentation width identifier"),s=i+y-1,o=!0,e.position++;else break}let l=!1;for(;Te(e.input.charCodeAt(e.position));)l=!0,e.position++;l&&e.input.charCodeAt(e.position)===35&&Zi(e),x(e.input.charCodeAt(e.position))?nt(e):e.input.charCodeAt(e.position)!==0&&m(e,"a line break is expected");let c=o?s:-1,u=0,p=e.position,f=e.position;for(;e.input.charCodeAt(e.position)!==0;){let v=e.position,y=0;for(;e.input.charCodeAt(v+y)===32;)y++;let w=e.input.charCodeAt(v+y);if(w===0){c>=0?y>c&&(f=v+y):y>0&&(f=v+y);break}if(Qt(e))break;if(!o&&c===-1&&x(w)&&(u=Math.max(u,y)),!o&&c===-1&&!x(w)&&(w===9&&y<i&&(e.position=v+y,m(e,"tab characters must not be used in indentation")),y>=i&&y<u&&(e.position=v+y,m(e,"bad indentation of a mapping entry"))),c===-1&&w!==0&&!x(w)&&y<i){e.lineIndent=y,e.position=v+y;break}!o&&w!==0&&!x(w)&&c===-1&&(c=y);let T=c===-1?i+1:c;if(w!==0&&!x(w)&&y<T){e.lineIndent=y,e.position=v+y;break}Zi(e),f=e.position,x(e.input.charCodeAt(e.position))&&(nt(e),f=e.position)}return Cn(e,p,f),Se(e,p,f,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,a,r,c),!0}function uo(e,i){let t=e.input.charCodeAt(e.position),n=i===$e;if(t===0||H(t)||t===35||t===38||t===42||t===33||t===124||t===62||t===39||t===34||t===37||t===64||t===96||ae(t))return!1;if(t===63||t===45){let r=e.input.charCodeAt(e.position+1);if(Z(r)||n&&ae(r))return!1}return!0}function ho(e,i,t,n){if(!uo(e,t))return!1;let r=e.position,s=e.position,o=e.input.charCodeAt(e.position),a=t===$e,l=!1;for(;o!==0&&!Qt(e);){if(o===58){let c=e.input.charCodeAt(e.position+1);if(Z(c)||a&&ae(c))break}else if(o===35){if(H(e.input.charCodeAt(e.position-1)))break}else{if(a&&ae(o))break;if(x(o)){let c=e.position,u=e.line,p=e.lineStart,f=e.lineIndent;if(C(e,!1),e.lineIndent>=i){l=!0,o=e.input.charCodeAt(e.position);continue}e.position=c,e.line=u,e.lineStart=p,e.lineIndent=f;break}}Te(o)||(s=e.position+1),o=e.input.charCodeAt(++e.position)}return s===r?!1:(Cn(e,r,s),Se(e,r,s,n.anchorStart,n.anchorEnd,n.tagStart,n.tagEnd,g.PLAIN,D.CLIP,-1,!l),!0)}function Fe(e,i){let t=e.line;C(e,!0),(e.line>t&&e.lineIndent<i||e.firstTabInLine!==-1&&e.lineIndent<i)&&m(e,"deficient indentation")}function po(e,i,t){let n=e.input.charCodeAt(e.position),r=n===123,s=e.position,o=!0;if(n!==91&&n!==123)return!1;let a=r?125:93;for(r?xn(e,s,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,R.FLOW):Tn(e,s,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,R.FLOW),e.position++;e.input.charCodeAt(e.position)!==0;){Fe(e,i);let l=e.input.charCodeAt(e.position);if(l===a)return e.position++,we(e),!0;o?l===44&&m(e,"expected the node content, but found ','"):m(e,"missed comma between flow collection entries");let c=!1,u=!1;l===63&&H(e.input.charCodeAt(e.position+1))&&(c=u=!0,e.position+=1,Fe(e,i));let p=e.line,f=_e(e),v=Ae(e,i,$e,!1,!0);Fe(e,i),l=e.input.charCodeAt(e.position),(r||u||e.line===p)&&l===58?(c=!0,e.position++,Fe(e,i),r||Gi(e,f),v||P(e),Ae(e,i,$e,!1,!0)||P(e),Fe(e,i),r||we(e)):r&&c?(v||P(e),P(e)):r?P(e):c&&(Gi(e,f),v||P(e),P(e),we(e)),l=e.input.charCodeAt(e.position),l===44?(o=!0,e.position++):o=!1}m(e,"unexpected end of the stream within a flow collection")}function Qi(e,i,t){if(e.firstTabInLine!==-1||e.input.charCodeAt(e.position)!==45||!Z(e.input.charCodeAt(e.position+1)))return!1;for(Tn(e,e.position,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,R.BLOCK);e.input.charCodeAt(e.position)===45&&Z(e.input.charCodeAt(e.position+1));){e.firstTabInLine!==-1&&(e.position=e.firstTabInLine,m(e,"tab characters must not be used in indentation"));let n=e.line;e.position++;let r=C(e,!0)>0;if(e.firstTabInLine!==-1&&e.input.charCodeAt(e.position)===45&&Z(e.input.charCodeAt(e.position+1))&&m(e,"bad indentation of a sequence entry"),r&&e.lineIndent<=i?P(e):Ae(e,i,kn,!1,!0),C(e,!0),e.lineIndent<i||e.position>=e.length)break;e.lineIndent>i&&m(e,"bad indentation of a sequence entry"),e.line===n&&e.input.charCodeAt(e.position)===45&&Z(e.input.charCodeAt(e.position+1))&&m(e,"bad indentation of a sequence entry")}return we(e),!0}function Rt(e,i,t,n){let r=!1,s=!1,o=!1,a=!1;if(e.firstTabInLine!==-1)return!1;let l=e.input.charCodeAt(e.position);for(;l!==0;){!r&&e.firstTabInLine!==-1&&(e.position=e.firstTabInLine,m(e,"tab characters must not be used in indentation"));let c=e.input.charCodeAt(e.position+1),u=e.line;if((l===63||l===58)&&Z(c))o||(xn(e,e.position,n.anchorStart,n.anchorEnd,n.tagStart,n.tagEnd,R.BLOCK),o=!0),l===63?(r&&P(e),s=!0,r=!0):(r||(P(e),s=!0),r=!1),e.position+=1,a=!0;else{r&&(P(e),r=!1);let p=_e(e);if(!Ae(e,t,$n,!1,!0))break;if(e.line===u){for(l=e.input.charCodeAt(e.position);Te(l);)l=e.input.charCodeAt(++e.position);if(l===58)l=e.input.charCodeAt(++e.position),Z(l)||m(e,"a whitespace character is expected after the key-value separator within a block mapping"),o||(e.events.splice(p.eventsLength,0,{type:A.MAPPING,start:p.position,anchorStart:n.anchorStart,anchorEnd:n.anchorEnd,tagStart:n.tagStart,tagEnd:n.tagEnd,style:R.BLOCK}),o=!0),s=!0,r=!1,a=!1;else if(s)m(e,"expected ':' after a mapping key");else return n.anchorStart!==b||n.tagStart!==b?(be(e,p),!1):!0}else if(s)m(e,"can not read a block mapping entry; a multiline key may not be an implicit key");else return n.anchorStart!==b||n.tagStart!==b?(be(e,p),!1):!0}if(Ae(e,i,it,!0,a)&&(a=!1),r||a&&(P(e),a=!1),C(e,!0),l=e.input.charCodeAt(e.position),(e.line===u||e.lineIndent>i)&&l!==0)m(e,"bad indentation of a mapping entry");else if(e.lineIndent<i)break}return s?(r&&P(e),o&&we(e),!0):!1}function Ae(e,i,t,n,r,s=!0){e.depth>=e.maxDepth&&m(e,`nesting exceeded maxDepth (${e.maxDepth})`),e.depth++;let o=1,a=!1,l=!1,c=null,u=Vi(),p=t===it||t===kn,f=p,v=p;if(n&&C(e,!0)&&(a=!0,e.lineIndent>i?o=1:e.lineIndent===i?o=0:o=-1),o===1)for(;;){let y=e.input.charCodeAt(e.position);if(y!==33&&y!==38||a&&o!==1)break;if(a&&v&&(u.tagStart!==b||u.anchorStart!==b)){let T=_e(e),q=i+1;if(Rt(e,e.position-e.lineStart,q,u)&&e.events[T.eventsLength]?.type===A.MAPPING)return e.depth--,!0;be(e,T)}if(a&&(y===33&&u.tagStart!==b||y===38&&u.anchorStart!==b))break;let w=_e(e);if(!ro(e,u,t===$e)&&!so(e,u))break;c===null&&(c=w),C(e,!0)?(a=!0,f=v,e.lineIndent>i?o=1:e.lineIndent===i?o=0:o=-1):f=!1}if(f&&(f=a||r),o===1||t===it){let y=t===$e||t===$n?i:i+1,w=e.position-e.lineStart;if(o===1)if(f&&(Qi(e,w,u)||Rt(e,w,y,u))||po(e,y,u))l=!0;else{let T=e.input.charCodeAt(e.position);if(c!==null&&s&&v&&!f&&T!==124&&T!==62){let q=_e(e),ge=c.position-c.lineStart;be(e,c),Rt(e,ge,y,Vi())&&e.events[q.eventsLength]?.type===A.MAPPING?l=!0:be(e,q)}!l&&(p&&co(e,y,u)||ao(e,y,u)||lo(e,y,u)||oo(e,u)||ho(e,y,t,u))&&(l=!0)}else o===0&&(l=f&&Qi(e,w,u))}return p=p&&!l,!l&&(u.anchorStart!==b||u.tagStart!==b||p)&&(Se(e,b,b,u.anchorStart,u.anchorEnd,u.tagStart,u.tagEnd,g.PLAIN),l=!0),e.depth--,l||u.anchorStart!==b||u.tagStart!==b}function fo(e){if(e.lineIndent>0||e.input.charCodeAt(e.position)!==37)return!1;e.position++;let i=e.position;for(;e.input.charCodeAt(e.position)!==0&&!H(e.input.charCodeAt(e.position));)e.position++;let t=e.input.slice(i,e.position),n=[];for(t.length===0&&m(e,"directive name must not be less than one character in length");e.input.charCodeAt(e.position)!==0&&!x(e.input.charCodeAt(e.position));){for(;Te(e.input.charCodeAt(e.position));)e.position++;if(e.input.charCodeAt(e.position)===35||x(e.input.charCodeAt(e.position))||e.input.charCodeAt(e.position)===0)break;let r=e.position;for(;e.input.charCodeAt(e.position)!==0&&!H(e.input.charCodeAt(e.position));)e.position++;n.push(e.input.slice(r,e.position))}if(x(e.input.charCodeAt(e.position))&&nt(e),t==="YAML"){e.directives.some(s=>s.kind==="yaml")&&m(e,"duplication of %YAML directive"),n.length!==1&&m(e,"YAML directive accepts exactly one argument");let r=/^([0-9]+)\.([0-9]+)$/.exec(n[0]);r===null&&m(e,"ill-formed argument of the YAML directive"),parseInt(r[1],10)!==1&&m(e,"unacceptable YAML version of the document"),e.directives.push({kind:"yaml",version:n[0]})}else if(t==="TAG"){n.length!==2&&m(e,"TAG directive accepts exactly two arguments");let[r,s]=n;An.test(r)||m(e,"ill-formed tag handle (first argument) of the TAG directive"),bn.call(e.tagHandlers,r)&&m(e,`there is a previously declared suffix for "${r}" tag handle`),Qs.test(s)||m(e,"ill-formed tag prefix (second argument) of the TAG directive"),e.tagHandlers[r]=s,e.directives.push({kind:"tag",handle:r,prefix:s})}return!0}function mo(e){e.directives=[],e.tagHandlers=Object.create(null);let i=!1;for(C(e,!0);fo(e);)i=!0,C(e,!0);let t=!1,n=!1,r=!0;if(e.lineIndent===0&&e.input.charCodeAt(e.position)===45&&e.input.charCodeAt(e.position+1)===45&&e.input.charCodeAt(e.position+2)===45&&Z(e.input.charCodeAt(e.position+3))){t=!0;let a=e.line;e.position+=3,C(e,!0),r=e.line>a}else i&&m(e,"directives end mark is expected");let s=e.events.length;if(!t&&e.position===e.lineStart&&e.input.charCodeAt(e.position)===46&&ke(e)){let a=e.line;e.position+=3,C(e,!0),e.line===a&&e.position<e.length&&m(e,"end of the stream or a document separator is expected");return}if(Js(e,t,!1),Ae(e,e.lineIndent-1,it,!1,r,r)||P(e),C(e,!0),e.position===e.lineStart&&ke(e)&&(n=e.input.charCodeAt(e.position)===46,n)){let a=e.line;e.position+=3,C(e,!0),e.line===a&&e.position<e.length&&m(e,"end of the stream or a document separator is expected")}let o=e.events[s];o?.type===A.DOCUMENT&&(o.explicitEnd=n),we(e),!n&&e.position<e.length&&!Qt(e)&&m(e,"end of the stream or a document separator is expected")}function go(e,i){let t=e.indexOf("\0");t!==-1&&X.throwAt(e,t,"null byte is not allowed in input",i?.filename);let n={...Zt,...i,input:[e,"\0"].join(""),length:e.length,position:0,line:0,lineStart:0,lineIndent:0,firstTabInLine:-1,depth:0,directives:[],tagHandlers:Object.create(null),events:[]};for(;n.position<n.length&&(En(n),C(n,!0),!(n.position>=n.length));){let r=n.position;mo(n),n.position===r&&m(n,"can not read a document")}return n.events}var vo={...Zt,...Vt};function yo(e,i={}){let t={...vo,...i},n=String(e),r=Object.keys(Zt),s=Object.keys(Vt);return Ys(go(n,Dt(t,r)),{...Dt(t,s),source:n})}function Nn(e,i){let t=yo(e,i);if(t.length===0)throw new X("expected a document, but the input is empty");if(t.length===1)return t[0];throw new X("expected a single document in the stream, but found more")}var oe=Symbol("INVALID");function wo(e){let i=new Set([e.defaultScalarTag,e.defaultSequenceTag,e.defaultMappingTag].filter(s=>s!==void 0)),t=e.implicitScalarTags,n=e.tags.filter(s=>!(s.nodeKind==="scalar"&&s.implicit)&&!i.has(s)),r=e.tags.filter(s=>i.has(s));return[...t.map(s=>({tag:s,implicitTag:!0})),...n.map(s=>({tag:s,implicitTag:!1})),...r.map(s=>({tag:s,implicitTag:!0}))]}function _o(e,i){for(let t=0,n=e.representTypes.length;t<n;t+=1){let{tag:r,implicitTag:s}=e.representTypes[t];if(r.identify(i)){let o;return r.matchByTagPrefix?o=r.representTagName(i):o=r.tagName,{tag:r,tagName:o,implicitTag:s}}}return null}function Ue(e,i){if(!e.noRefs&&i!==null&&typeof i=="object"){let c=e.refs.get(i);if(c)return c.anchor===void 0&&(c.anchor=`ref_${e.refCounter++}`),{kind:"alias",anchor:c.anchor}}let t=_o(e,i);if(!t){if(i===void 0||e.skipInvalid)return oe;throw new X(`unacceptable kind of an object to dump ${Object.prototype.toString.call(i)}`)}let{tag:n,tagName:r,implicitTag:s}=t,o=s?r:yn(r);if(n.nodeKind==="scalar")return{kind:"scalar",tag:o,tagged:!s,style:g.PLAIN,value:n.represent(i)};if(n.nodeKind==="sequence"){let c=n.represent(i),u={kind:"sequence",tag:o,tagged:!s,style:R.BLOCK,items:[]};e.noRefs||e.refs.set(i,u);for(let p=0,f=c.length;p<f;p+=1){let v=Ue(e,c[p]);v===oe&&c[p]===void 0&&(v=Ue(e,null)),v!==oe&&u.items.push(v)}return u}let a=n.represent(i),l={kind:"mapping",tag:o,tagged:!s,style:R.BLOCK,items:[]};e.noRefs||e.refs.set(i,l);for(let[c,u]of a){let p=Ue(e,c);if(p===oe)continue;let f=Ue(e,u);f!==oe&&l.items.push({key:p,value:f})}return l}function bo(e,i,t={}){let n=Ue({representTypes:wo(i),noRefs:t.noRefs??!1,skipInvalid:t.skipInvalid??!1,refs:new Map,refCounter:0},e);return[{contents:n===oe?null:n,directives:[]}]}var $o=Symbol("visit:break"),On=Symbol("visit:skip");function et(e,i,t){let n=i(e,t);if(n===$o)return!0;if(n===On)return!1;let r=t.depth+1;switch(e.kind){case"sequence":for(let s of e.items)if(et(s,i,{depth:r,parent:e,isKey:!1}))return!0;break;case"mapping":for(let{key:s,value:o}of e.items)if(et(s,i,{depth:r,parent:e,isKey:!0})||et(o,i,{depth:r,parent:e,isKey:!1}))return!0}return!1}function Ln(e,i){for(let t of e)if(t.contents&&et(t.contents,i,{depth:0,parent:null,isKey:!1}))return}function lt(e,i){return(e&1<<i)!==0}var Ji={applyQuoteFlowKeysOption:ko,doubleQuoteForInvisibles:Ao,doubleQuoteWhitespaceOnly:So,applyForceQuotesOption:To,tryLongOrMultilineAsBlock:xo,forbidRootBlockScalarWithIndentIndicator:Eo,quoteInvalidPlain:Co,fallbackToDoubleQuoted:No};function In(e){return e.presenterOptions.quoteStyle==="single"&&lt(e.allowedStylesMask,g.SINGLE_QUOTED)?g.SINGLE_QUOTED:g.DOUBLE_QUOTED}function ko(e){e.presenterOptions.quoteFlowKeys&&(!e.isKey||!e.flowOnly||e.style!==g.PLAIN||(e.style=g.DOUBLE_QUOTED))}function Ao(e){e.style===g.PLAIN&&/[\t\x7F-\xA0\u2028\u2029\uFEFF\uFFFE\uFFFF]/.test(e.node.value)&&(e.style=g.DOUBLE_QUOTED)}function So(e){e.style===g.PLAIN&&/^\s+$/.test(e.node.value)&&(e.style=g.DOUBLE_QUOTED)}function To(e){e.presenterOptions.forceQuotes&&(e.isKey||e.style!==g.PLAIN||e.node.tag===e.presenterOptions.schema.defaultScalarTag.tagName&&(e.style=e.node.value.includes(`
`)?g.DOUBLE_QUOTED:In(e)))}function xo(e){if(e.style!==g.PLAIN||e.isKey)return;let i=e.node.value,t=i.indexOf(`
`)!==-1;if(!lt(e.allowedStylesMask,g.LITERAL_BLOCK)){t&&(e.style=g.DOUBLE_QUOTED);return}let n=e.presenterOptions.lineWidth;if(n===-1){t&&(e.style=g.LITERAL_BLOCK);return}let r=Math.max(Math.min(n,40),n-e.shiftOfContent),s=0,o=!1;for(;s<=i.length;){let a=i.length,l=i.indexOf(`
`,s);l!==-1&&(a=l);let c=i.slice(s,a);if(c.length>r&&c[0]!==" "&&/ [^ \t]/.test(c)&&(o=!0),l===-1)break;s=l+1}o?e.style=g.FOLDED_BLOCK:t&&(e.style=g.LITERAL_BLOCK)}function Eo(e){e.parent===null&&(e.style!==g.LITERAL_BLOCK&&e.style!==g.FOLDED_BLOCK||/^\n* /.test(e.node.value)&&(e.style=g.DOUBLE_QUOTED))}function Co(e){e.style===g.PLAIN&&!lt(e.allowedStylesMask,g.PLAIN)&&(e.style=In(e))}function No(e){lt(e.allowedStylesMask,e.style)||(e.style=g.DOUBLE_QUOTED)}function De(e,i){return e|1<<i}var Oo="[\\x09\\x0A\\x0D\\x20-\\x7E\\x85\\xA0-\\uD7FF\\uE000-\\uFFFD\\u{10000}-\\u{10FFFF}]",Lo="[\\n\\r]",Io="\\uFEFF",Jt="[ \\t]",Pn=`(?:(?!(?:${Lo}|${Io}))${Oo})`,ct=`(?:(?!${Jt})${Pn})`,Rn="[\\x09\\x20-\\uD7FF\\uE000-\\uFFFF\\u{10000}-\\u{10FFFF}]",Mn="[-?:,\\[\\]{}#&*!|>'\"%@`]",Po="[,\\[\\]{}]",zt=ct,qt=`(?:(?!${Po})${ct})`,Ro=`(?:(?:(?!${Mn})${ct})|[?:-](?=${zt}))`,Mo=`(?:(?:(?!${Mn})${ct})|[?:-](?=${qt}))`,Fn=`(?:(?:(?![:#])${zt})|:(?=${zt}))#*`,Dn=`(?:(?:(?![:#])${qt})|:(?=${qt}))#*`,Un=`(?:${Jt}*${Fn})*`,Bn=`(?:${Jt}*${Dn})*`,zn=`${Ro}#*${Un}`,qn=`${Mo}#*${Bn}`,Fo=zn,Do=qn,Uo=`\\n+${Fn}${Un}`,Bo=`\\n+${Dn}${Bn}`,zo=`${zn}(?:${Uo})*`,qo=`${qn}(?:${Bo})*`,Ho=new RegExp(`^(?:${zo})$`,"u"),Ko=new RegExp(`^(?:${qo})$`,"u"),Wo=new RegExp(`^(?:${Fo})$`,"u"),Yo=new RegExp(`^(?:${Do})$`,"u"),jo=new RegExp(`^(?:${Rn})*$`,"u"),Go=new RegExp(`^(?:${Rn}|\\n)*$`,"u"),Vo=new RegExp(`^(?:${Pn}|\\n)*$`,"u"),Zo=/^(?:---|\.\.\.)(?=$|[ \t\n\r])/,Xt=/^(?:---|\.\.\.)(?=$|[ \t\n\r])/m;function Qo(e){let i=e.node.value;if(i===""&&!e.node.tagged&&e.node.tag===e.presenterOptions.schema.defaultScalarTag.tagName)return!1;if(i!==""){if(!(e.isKey?e.flowOnly?Yo:Wo:e.flowOnly?Ko:Ho).test(i)||e.shiftOfFirstLine===0&&Zo.test(i))return!1;if(e.shiftOfContent===0){let n=i.indexOf(`
`);if(n!==-1){let r=i.slice(n+1);if(Xt.test(r))return!1}}}let t=e.presenterOptions.schema.checkImplicitScalarTag(i).tagName;return!(!e.node.tagged&&t!==e.node.tag||!e.node.tagged&&i==="="&&t===e.presenterOptions.schema.defaultScalarTag.tagName)}function Jo(e){let i=e.node.value;if(!(e.isKey?jo:Go).test(i)||/[ \t]\n|\n[ \t]/.test(i))return!1;if(!e.isKey&&e.shiftOfContent===0){let t=i.indexOf(`
`);if(t!==-1&&Xt.test(i.slice(t+1)))return!1}return!0}function Xo(e){if(e.flowOnly||!Vo.test(e.node.value))return!1;let i=e.shiftOfContent-e.shiftOfParent;return!(i<1||i>9&&/^\n* /.test(e.node.value)||e.shiftOfContent===0&&Xt.test(e.node.value))}function ea(e){let i=De(0,g.DOUBLE_QUOTED);Qo(e)&&(i=De(i,g.PLAIN)),Jo(e)&&(i=De(i,g.SINGLE_QUOTED)),Xo(e)&&(i=De(De(i,g.LITERAL_BLOCK),g.FOLDED_BLOCK)),e.allowedStylesMask=i}function ta(e){switch(e.style){case g.PLAIN:return ia(e);case g.SINGLE_QUOTED:return na(e);case g.LITERAL_BLOCK:return ra(e);case g.FOLDED_BLOCK:return sa(e);case g.DOUBLE_QUOTED:return oa(e)}}function ia(e){return Hn(e.node.value,e.shiftOfContent)}function na(e){return`'${Hn(e.node.value,e.shiftOfContent).replace(/'/g,"''")}'`}function ra(e){let i=e.node.value;return"|"+Wn(i,e.shiftOfParent,e.shiftOfContent)+Yn(Kn(i,e.shiftOfContent))}function sa(e){let i=e.node.value,t=e.presenterOptions.lineWidth,n=1/0;return t!==-1&&(n=Math.max(Math.min(t,40),t-e.shiftOfContent)),">"+Wn(i,e.shiftOfParent,e.shiftOfContent)+Yn(Kn(la(i,n),e.shiftOfContent))}function oa(e){return`"${ua(e.node.value)}"`}function Hn(e,i){let t=e.indexOf(`
`);if(t===-1)return e;let n=" ".repeat(i),r=e.slice(0,t),s=/(\n+)([^\n]*)/g;s.lastIndex=t;let o;for(;o=s.exec(e);){let a=o[1].length,l=o[2];r+=`
`.repeat(a+1)+n+l}return r}function Kn(e,i){let t=" ".repeat(i),n=0,r="",s=e.length;for(;n<s;){let o,a=e.indexOf(`
`,n);a===-1?(o=e.slice(n),n=s):(o=e.slice(n,a+1),n=a+1),o.length&&o!==`
`&&(r+=t),r+=o}return r}function aa(e){return/^\n* /.test(e)}function Wn(e,i,t){let n=aa(e)?String(t-i):"",r=e[e.length-1]===`
`;return`${n}${r&&(e[e.length-2]===`
`||e===`
`)?"+":r?"":"-"}
`}function Yn(e){return e[e.length-1]===`
`?e.slice(0,-1):e}function Ht(e){return e===" "||e==="	"}function Xi(e,i){if(e===""||Ht(e[0]))return e;let t=/ [^ \t]/g,n,r=0,s,o=0,a=0,l="";for(;n=t.exec(e);)a=n.index,a-r>i&&(s=o>r?o:a,l+=`
${e.slice(r,s)}`,r=s+1),o=a;return l+=`
`,e.length-r>i&&o>r?l+=`${e.slice(r,o)}
${e.slice(o+1)}`:l+=e.slice(r),l.slice(1)}function la(e,i){let t=/(\n+)([^\n]*)/g,n=e.indexOf(`
`);n===-1&&(n=e.length),t.lastIndex=n;let r=Xi(e.slice(0,n),i),s=e[0]===`
`||Ht(e[0]),o,a;for(;a=t.exec(e);){let l=a[1],c=a[2];o=c!==""&&Ht(c[0]),r+=l+(!s&&!o&&c!==""?`
`:"")+Xi(c,i),s=o}return r}var ca=/["\\\x00-\x1F\x7F-\xA0\u2028\u2029\uD800-\uDFFF\uFEFF\uFFFE\uFFFF]/gu;function da(e){switch(e){case"\0":return"\\0";case"\x07":return"\\a";case"\b":return"\\b";case"	":return"\\t";case`
`:return"\\n";case"\v":return"\\v";case"\f":return"\\f";case"\r":return"\\r";case"\x1B":return"\\e";case'"':return'\\"';case"\\":return"\\\\";case"\x85":return"\\N";case"\xA0":return"\\_";case"\u2028":return"\\L";case"\u2029":return"\\P"}let i=e.charCodeAt(0),t=i.toString(16).toUpperCase();return i<=255?`\\x${"0".repeat(2-t.length)}${t}`:`\\u${"0".repeat(4-t.length)}${t}`}function ua(e){return e.replace(ca,da)}var rt=10,ei={indent:2,seqNoIndent:!1,seqInlineFirst:!0,lineWidth:80,flowBracketPadding:!1,flowSkipCommaSpace:!1,flowSkipColonSpace:!1,quoteFlowKeys:!1,quoteStyle:"single",forceQuotes:!1,scalarStyleRules:Object.keys(Ji).map(e=>Reflect.get(Ji,e)),tagBeforeAnchor:!1};function ha(e){return e.tagged?e.tag:yn(e.tag)}function pa(e){let i={...ei,...e};return i.flowSkipColonSpace&&(i.quoteFlowKeys=!0),{...i,defaultScalarTagName:i.schema.defaultScalarTag.tagName,openEnded:!1}}function Kt(e,i){return`
${" ".repeat(e.indent*i)}`}function fa(e,i,t,n,r,s){return{node:i,parent:t,level:n,isKey:r,flowOnly:s,shiftOfParent:n===0?-1:e.indent*(n-1),shiftOfContent:e.indent*Math.max(1,n),shiftOfFirstLine:r&&!s?e.indent*(n-1):n===0?0:e.indent*n,presenterOptions:e,allowedStylesMask:0,style:i.style}}function ma(e,i,t){let n="";for(let s=0,o=t.items.length;s<o;s+=1){let a=Q(e,i,t.items[s],t,{}).text;s>0&&(n+=`,${e.flowSkipCommaSpace?"":" "}`),n+=a}let r=e.flowBracketPadding&&t.items.length>0?" ":"";return`[${r}${n}${r}]`}function en(e,i,t,n){let r="";for(let s=0,o=t.items.length;s<o;s+=1){let a=Q(e,i+1,t.items[s],t,{block:!0,compact:e.seqInlineFirst,isblockseq:!0}).text;(!n||r!=="")&&(r+=Kt(e,i)),a===""||rt===a.charCodeAt(0)?r+="-":r+="- ",r+=a}return r}function ga(e,i,t){let n="";for(let{key:s,value:o}of t.items){let a="";n!==""&&(a+=`,${e.flowSkipCommaSpace?"":" "}`);let l=Q(e,i,s,t,{iskey:!0}),c=l.text,u=Q(e,i,o,t,{}).text,p=e.flowSkipColonSpace||u===""?"":" ",f=s.kind==="scalar"&&l.noBody&&(s.tagged||s.anchor!==void 0),v=s.kind==="alias"||f?" ":"";a+=`${c}${v}:${p}${u}`,n+=a}let r=e.flowBracketPadding&&n!==""?" ":"";return`{${r}${n}${r}}`}function va(e,i,t,n){let r="";for(let s=0,o=t.items.length;s<o;s+=1){let a="";(!n||r!=="")&&(a+=Kt(e,i));let{key:l,value:c}=t.items[s],u=(l.kind==="mapping"||l.kind==="sequence")&&l.style===R.BLOCK&&l.items.length!==0||l.kind==="scalar"&&(l.style===g.LITERAL_BLOCK||l.style===g.FOLDED_BLOCK),p=u?Q(e,i+1,l,t,{block:!0,compact:!0,isblockseq:!Wt(e,l,i+1)}):Q(e,i+1,l,t,{block:!0,compact:!0,iskey:!0}),f=p.text,v=l.kind==="scalar"&&l.value.indexOf(`
`)!==-1,y=f.length>1024&&/^[\s\S]{1025}/u.test(f),w=u||v||y;w&&(f&&rt===f.charCodeAt(0)?a+="?":a+="? "),a+=f,w&&(a+=Kt(e,i));let T=Q(e,i+1,c,t,{block:!0,compact:w,isblockseq:w&&!Wt(e,c,i+1)}).text,q=l.kind==="scalar"&&p.noBody&&(l.tagged||l.anchor!==void 0),ge=!w&&(l.kind==="alias"||q)?" ":"";T===""||rt===T.charCodeAt(0)?a+=`${ge}:`:a+=`${ge}: `,a+=T,r+=a}return r}function Wt(e,i,t){return i.kind==="alias"?!0:i.tagged||i.anchor!==void 0||e.indent<2&&t>0}function Q(e,i,t,n,r){if(t.kind==="alias")return e.openEnded=!1,{text:`*${t.anchor}`,noBody:!1};let{block:s=!1,iskey:o=!1,isblockseq:a=!1}=r,l=r.compact??!1,c=t.anchor!==void 0;Wt(e,t,i)&&(l=!1);let u,p=t.tagged,f=s&&(t.kind==="mapping"||t.kind==="sequence")&&t.style===R.BLOCK&&t.items.length!==0;if(t.kind==="mapping")f?u=va(e,i,t,l):u=ga(e,i,t);else if(t.kind==="sequence")f?e.seqNoIndent&&!a&&i>0?u=en(e,i-1,t,l):u=en(e,i,t,l):u=ma(e,i,t);else{let w=fa(e,t,n,i,o,!s);ea(w);for(let T of e.scalarStyleRules)T(w);u=ta(w),e.openEnded=(w.style===g.LITERAL_BLOCK||w.style===g.FOLDED_BLOCK)&&(t.value===`
`||t.value.endsWith(`

`)),p=t.tagged||u===""&&w.flowOnly&&n?.kind==="sequence"&&!c||w.style!==g.PLAIN&&t.tag!==e.defaultScalarTagName}(t.kind==="mapping"||t.kind==="sequence")&&!f&&(e.openEnded=!1),f&&l&&i>0&&e.indent>2&&(u=`${" ".repeat(e.indent-2)}${u}`);let v=u==="",y=u;if(p||c){let w=[],T=p?ha(t):null,q=c?`&${t.anchor}`:null;e.tagBeforeAnchor?(T!==null&&w.push(T),q!==null&&w.push(q)):(q!==null&&w.push(q),T!==null&&w.push(T));let ge=u===""||u.charCodeAt(0)===rt?"":" ";y=`${w.join(" ")}${ge}${u}`}return{text:y,noBody:v}}function ya(e){return(e.kind==="sequence"||e.kind==="mapping")&&e.style===R.BLOCK&&e.items.length!==0&&!e.tagged&&e.anchor===void 0}function wa(e){let i="";for(let t of e.directives){if(t.kind==="yaml"){i+=`%YAML ${t.version}
`;continue}let{handle:n,prefix:r}=t;i+=`%TAG ${n} ${r}
`}return i}function _a(e,i){let t=pa(i),n="",r=!1;for(let s=0;s<e.length;s+=1){let o=e[s];t.openEnded=!1;let a=wa(o),l=a!=="",c=o.explicitStart||l||s>0&&!r;if(n+=a,o.contents===null)c&&(n+=`---
`);else if(c){let u=Q(t,0,o.contents,null,{block:!0,compact:!0}).text,p=u===""?"":l||ya(o.contents)?`
`:" ";n+=`---${p}${u}
`}else n+=Q(t,0,o.contents,null,{block:!0,compact:!0}).text+`
`;r=o.explicitEnd||t.openEnded,r&&(n+=`...
`)}return n}var ba={...ei,schema:xs,skipInvalid:!1,noRefs:!1,flowLevel:-1,sortKeys:!1,transform:()=>{}};function $a(e,i){let t=String(e),n=String(i);return t<n?-1:t>n?1:0}function ka(e,i){for(let t of e){let r=function(s){if(s.anchor!==void 0){let o=n.get(s.anchor);if(!o)return{kind:"alias",anchor:s.anchor};n.delete(s.anchor),s=o}if(s.kind==="sequence")for(let o=0;o<s.items.length;o++)s.items[o]=r(s.items[o]);else if(s.kind==="mapping")for(let o of s.items)o.key=r(o.key),o.value=r(o.value);return s},n=new Map;Ln([t],s=>{s.kind!=="alias"&&s.anchor!==void 0&&n.set(s.anchor,s),s.kind==="mapping"&&s.items.sort((o,a)=>i(o.key.kind==="scalar"?o.key.value:"",a.key.kind==="scalar"?a.key.value:""))}),n.size!==0&&t.contents&&(t.contents=r(t.contents))}}function jn(e,i={}){let t={...ba,...i},n=bo(e,t.schema,{noRefs:t.noRefs,skipInvalid:t.skipInvalid});return t.sortKeys&&ka(n,t.sortKeys===!0?$a:t.sortKeys),t.flowLevel>=0&&Ln(n,(r,s)=>{if(!(s.depth<t.flowLevel))return(r.kind==="sequence"||r.kind==="mapping")&&(r.style=R.FLOW),On}),t.transform(n),_a(n,{...Dt(t,Object.keys(ei)),schema:t.schema})}var al=A.DOCUMENT,ll=A.SEQUENCE,cl=A.MAPPING,dl=A.SCALAR,ul=A.ALIAS,hl=A.POP,pl=g.PLAIN,fl=g.SINGLE_QUOTED,ml=g.DOUBLE_QUOTED,gl=g.LITERAL_BLOCK,vl=g.FOLDED_BLOCK,yl=R.BLOCK,wl=R.FLOW,_l=D.CLIP,bl=D.STRIP,$l=D.KEEP;var Gn=e=>structuredClone(e),dt=(e,i)=>JSON.stringify(e)===JSON.stringify(i);function Vn(e){return e.length?jn(e).trimEnd():""}function Zn(e){if(!e.trim())return[];let i;try{i=Nn(e)}catch(n){let r=n instanceof Error?n.message.split(`
`)[0]:"";throw new Error(`This is not valid YAML: ${r}`)}let t=Array.isArray(i)?i:[i];if(!t.every(n=>typeof n=="object"&&n!==null))throw new Error("Enter a list of Home Assistant actions.");return t}function ti(e){return[{action:`${e.split(".")[0]}.press`,target:{entity_id:e}}]}function Be(e){let t=e[0]?.target?.entity_id;return typeof t=="string"&&/^(input_)?button\./.test(t)&&dt(e,ti(t))?t:null}function xe(e){let i=e?.message??"Something went wrong.",t=/^([a-z_]+(?:\[\d+\]|\.[a-z_]+)*): (.*)$/s.exec(i);return t?{path:t[1].replace(/^(zones|passages|occupancy_rules)\[\d+\]\./,"").replace(/\[(\d+)\]/g,".$1"),message:t[2]}:{path:"",message:i}}var M=class{constructor(i){this.host=i;this.error=null;this.saving=!1;this.key=null;this.typed=new Map;this.invalid=new Map}load(i,t){this.key===i&&(this.dirty||dt(this.original,t))||this.reset(i,t)}reset(i,t){this.key=i,this.original=t,this.value=Gn(t),this.error=null,this.typed.clear(),this.invalid.clear()}discard(){this.reset(this.key??"",this.original),this.host.requestUpdate()}get dirty(){return this.key!==null&&(this.invalid.size>0||!dt(this.original,this.value))}get changes(){let[i,t]=[this.original,this.value],n=Object.entries(t).filter(([r,s])=>!dt(i[r],s));return Object.fromEntries(n)}get(i){return i.split(".").reduce((t,n)=>t?.[n],this.value)}set(i,t){let n=i.split("."),r=n.pop(),s=n.reduce((o,a)=>o[a],this.value);s[r]=t,this.touch(i)}forget(i){for(let t of[this.typed,this.invalid])for(let n of t.keys())n.startsWith(i)&&t.delete(n)}type(i,t,n){this.typed.set(i,t);try{this.set(i,n(t)),this.invalid.delete(i)}catch(r){this.invalid.set(i,r.message),this.touch(i)}this.host.requestUpdate()}text(i,t){return this.typed.get(i)??t}problem(i){let t=this.invalid.get(i);return t||(this.error?.path===i?this.error.message:null)}async save(i){if(this.saving)return!1;if(this.invalid.size)return this.error={path:"",message:"Correct the marked fields first."},this.host.requestUpdate(),!1;let t=Gn(this.value);this.saving=!0,this.error=null,this.host.requestUpdate();try{return await i(),this.original=t,this.dirty||this.typed.clear(),!0}catch(n){return this.error=xe(n),!1}finally{this.saving=!1,this.host.requestUpdate()}}touch(i){(this.error?.path===i||this.error?.path==="")&&(this.error=null),this.host.requestUpdate()}};var Y=F`
  :host {
    display: block;
    color: var(--primary-text-color, #212121);
    --line: var(--divider-color, rgba(0, 0, 0, 0.12));
    --muted: var(--secondary-text-color, #727272);
    --accent: var(--primary-color, #03a9f4);
    --bad: var(--error-color, #db4437);
    --good: var(--success-color, #43a047);
    --caution: var(--warning-color, #ffa600);
  }
  * {
    box-sizing: border-box;
  }
  h2,
  h3,
  p {
    margin: 0;
  }
  h2 {
    font-size: 1.15rem;
    font-weight: 500;
  }
  h3 {
    font-size: 1rem;
    font-weight: 500;
  }
  .stack {
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  .card {
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-width: 0;
    padding: 16px;
    background: var(--ha-card-background, var(--card-background-color, #fff));
    border: 1px solid var(--ha-card-border-color, var(--line));
    border-radius: var(--ha-card-border-radius, 12px);
  }
  /* Below the header when a link goes to it. */
  .card[id] {
    scroll-margin-top: calc(var(--header-height, 56px) + 60px);
  }
  pre {
    margin: 0;
    padding: 10px 12px;
    overflow-x: auto;
    font-size: 0.8125rem;
    background: var(--secondary-background-color, #f5f5f5);
    border-radius: 6px;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
    gap: 12px 16px;
    align-items: start;
  }
  .cards {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(min(100%, 340px), 1fr));
    gap: 16px;
  }
  .row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }
  .row > .grow {
    flex: 1 1 160px;
    min-width: 0;
  }
  .muted,
  small {
    color: var(--muted);
    font-size: 0.875rem;
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }
  .field > label,
  legend {
    font-size: 0.875rem;
    font-weight: 500;
  }
  .wrong {
    color: var(--bad);
    font-size: 0.875rem;
  }
  fieldset {
    min-width: 0;
    margin: 0;
    padding: 0;
    border: 0;
  }
  fieldset:disabled {
    opacity: 0.75;
  }
  input,
  select,
  textarea,
  button {
    font: inherit;
    color: inherit;
  }
  input:not([type="checkbox"]),
  select,
  textarea {
    width: 100%;
    min-width: 0;
    min-height: 40px;
    padding: 8px;
    background: var(--input-fill-color, var(--secondary-background-color, #f5f5f5));
    border: 1px solid var(--line);
    border-radius: 6px;
  }
  option {
    color: var(--primary-text-color, #212121);
    background: var(--card-background-color, #fff);
  }
  textarea {
    min-height: 130px;
    font-family: ui-monospace, Consolas, monospace;
    font-size: 0.875rem;
    resize: vertical;
  }
  [aria-invalid="true"] {
    border-color: var(--bad) !important;
  }
  .suffix {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .suffix span {
    color: var(--muted);
    white-space: nowrap;
  }
  .check {
    display: flex;
    align-items: center;
    gap: 10px;
    min-height: 40px;
    cursor: pointer;
  }
  input[type="checkbox"] {
    flex: none;
    width: 20px;
    height: 20px;
    margin: 0;
    accent-color: var(--accent);
  }
  button {
    min-height: 40px;
    padding: 8px 14px;
    background: transparent;
    border: 1px solid var(--line);
    border-radius: 20px;
    cursor: pointer;
  }
  button:hover:not(:disabled) {
    background: var(--secondary-background-color, #f5f5f5);
  }
  button:disabled {
    opacity: 0.5;
    cursor: default;
  }
  button.primary {
    color: var(--text-primary-color, #fff);
    background: var(--accent);
    border-color: var(--accent);
  }
  button.danger {
    color: var(--bad);
    border-color: var(--bad);
  }
  button[aria-pressed="true"],
  button[aria-selected="true"] {
    border-color: var(--accent);
    box-shadow: inset 0 0 0 1px var(--accent);
  }
  :focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }
  .note {
    padding: 10px 12px;
    border-left: 4px solid var(--accent);
    border-radius: 4px;
    background: var(--secondary-background-color, #f5f5f5);
    font-size: 0.9rem;
    overflow-wrap: anywhere;
  }
  .note.caution {
    border-left-color: var(--caution);
  }
  .note.bad {
    border-left-color: var(--bad);
  }
  .note.good {
    border-left-color: var(--good);
  }
  .savebar {
    position: sticky;
    bottom: 8px;
    z-index: 2;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    padding: 12px 16px;
    background: var(--card-background-color, #fff);
    border: 1px solid var(--accent);
    border-radius: 12px;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.25);
  }
  .savebar > :first-child {
    flex: 1 1 180px;
    min-width: 0;
    overflow-wrap: anywhere;
  }
  dl {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 6px 16px;
    margin: 0;
  }
  dt {
    color: var(--muted);
  }
  dd {
    margin: 0;
    overflow-wrap: anywhere;
  }
`;var ii=[["overview","Overview"],["zones","Zones"],["camera","Camera"],["passages","Passages"],["occupancy","Occupancy"],["schedule","Schedule"],["history","History"],["settings","Settings"]],O=class extends I{constructor(){super(...arguments);this.busy=0}static{this.styles=[Y]}static{this.properties={app:{attribute:!1}}}get form(){return null}get config(){return this.app.data.config}get working(){return this.busy>0}shouldUpdate(t){return!!this.app}updated(t){let{section:n}=this.app,r=n?this.renderRoot.querySelector(`#${n}`):null;r&&(this.app.arrived(),r.scrollIntoView({block:"start"}),r.querySelector("input, select, textarea, mowsense-entity-picker")?.focus({preventScroll:!0}),r.animate([{boxShadow:"0 0 0 4px var(--accent)"},{boxShadow:"0 0 0 4px transparent"}],2500))}render(){return d`<div class="stack">${this.content()}</div>`}async run(t,n,r){this.busy++,this.requestUpdate();try{let s=await this.app.call(t,n);return r&&this.app.notify(typeof r=="string"?r:r(s)),s}catch(s){this.app.notify(xe(s).message,!0);return}finally{this.busy--,this.requestUpdate()}}zoneName(t){return this.config.zones.find(n=>n.id===t)?.name??(t?"Deleted zone":"")}zonePicker(){let{zones:t}=this.config;return t.length?d`<div class="row" role="group" aria-label="Zone">
      ${t.map(n=>d`<button
            type="button"
            aria-pressed=${n.id===this.app.zone?.id?"true":"false"}
            @click=${()=>this.app.selectZone(n.id)}
          >
            ${n.name}
          </button>`)}
    </div>`:d`<div class="card">
        <p>There are no zones yet.</p>
        ${this.app.isAdmin?d`<div class="row">
              <button type="button" class="primary" @click=${()=>this.app.open("zones")}>Add a zone</button>
            </div>`:h}
      </div>`}viewOnly(){return this.app.isAdmin?h:d`<p class="note">Only administrators can change this.</p>`}};function S(e,i){customElements.get(e)||customElements.define(e,i)}function ze(e,i){return Number(e.toFixed(i))}var ut=class{constructor(i){this.hass=i}get inches(){return this.hass.config.unit_system.accumulated_precipitation==="in"}get fahrenheit(){return this.hass.config.unit_system.temperature==="\xB0F"}label(i){return i==="length"?this.inches?"in":"mm":this.fahrenheit?"\xB0F":"\xB0C"}show(i,t){return t==="length"?this.inches?ze(i/25.4,2):ze(i,1):ze(this.fahrenheit?i*1.8+32:i,1)}store(i,t){return t==="length"?this.inches?ze(i*25.4,3):i:this.fahrenheit?ze((i-32)/1.8,3):i}text(i,t){return`${this.show(i,t)} ${this.label(t)}`}time(i,t="\u2013"){if(!i)return t;let n=this.hass.locale?.time_format,r={weekday:"short",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit",timeZone:this.hass.config.time_zone};return(n==="12"||n==="24")&&(r.hour12=n==="12"),new Intl.DateTimeFormat(this.hass.locale?.language,r).format(new Date(i))}};var le={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},Qn=e=>(...i)=>({_$litDirective$:e,values:i}),ht=class{constructor(i){}get _$AU(){return this._$AM._$AU}_$AT(i,t,n){this._$Ct=i,this._$AM=t,this._$Ci=n}_$AS(i,t){return this.update(i,t)}update(i,t){return this.render(...t)}};var{I:Rl}=Mi;var Jn=e=>e.strings===void 0;var Aa={},Xn=(e,i=Aa)=>e._$AH=i;var er=Qn(class extends ht{constructor(e){if(super(e),e.type!==le.PROPERTY&&e.type!==le.ATTRIBUTE&&e.type!==le.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!Jn(e))throw Error("`live` bindings can only contain a single expression")}render(e){return e}update(e,[i]){if(i===B||i===h)return i;let t=e.element,n=e.name;if(e.type===le.PROPERTY){if(i===t[n])return B}else if(e.type===le.BOOLEAN_ATTRIBUTE){if(!!i===t.hasAttribute(n))return B}else if(e.type===le.ATTRIBUTE&&t.getAttribute(n)===i+"")return B;return Xn(e),i}});var J=e=>`f-${e.replaceAll(".","-")}`;function de(e,i,t,n,r){let s=e.problem(i);return d`<div class="field">
    <label for=${J(i)}>${t}</label>
    ${r} ${n?d`<small>${n}</small>`:h}
    ${s?d`<span class="wrong" role="alert">${s}</span>`:h}
  </div>`}var qe=(e,i)=>e.problem(i)?"true":"false",ce=e=>e.target.value;function U(e,i,t,n={}){let r=e.get(i)??"";return de(e,i,t,n.help,d`<input
      id=${J(i)}
      type=${n.type??"text"}
      placeholder=${n.placeholder??""}
      aria-invalid=${qe(e,i)}
      .value=${r}
      @input=${s=>e.set(i,ce(s)||(n.optional?null:""))}
    />`)}function ee(e,i,t){return de(e,i,t,void 0,d`<input
      id=${J(i)}
      type="time"
      aria-label=${t}
      aria-invalid=${qe(e,i)}
      .value=${(e.get(i)??"").slice(0,5)}
      @change=${n=>{ce(n)&&e.set(i,`${ce(n)}:00`)}}
    />`)}function _(e,i,t,n={}){let{quantity:r,factor:s=1}=n,o=e.get(i),a=p=>Number(p.toFixed(6)),l=p=>r?r.units.show(p,r.kind):a(p/s),c=r?r.units.label(r.kind):n.unit,u=p=>{if(!p.trim()&&n.optional)return null;let f=Number(p.replace(",","."));if(!p.trim()||!Number.isFinite(f))throw new Error("Enter a number.");return r?r.units.store(f,r.kind):a(f*s)};return de(e,i,t,n.help,d`<div class="suffix">
      <input
        id=${J(i)}
        type="text"
        inputmode="decimal"
        placeholder=${n.placeholder??""}
        aria-invalid=${qe(e,i)}
        .value=${e.text(i,o==null?"":String(l(o)))}
        @input=${p=>e.type(i,ce(p),u)}
      />${c?d`<span>${c}</span>`:h}
    </div>`)}function L(e,i,t,n,r={}){let s=e.get(i)??"",o=n.some(([l])=>l===s),a=l=>{let c=ce(l)||null;e.set(i,c),r.onPick?.(c)};return de(e,i,t,r.help,d`<select id=${J(i)} aria-invalid=${qe(e,i)} @change=${a}>
      ${r.optional!==void 0||!s?d`<option value="" .selected=${!s}>${r.optional??"Choose\u2026"}</option>`:h}
      ${s&&!o?d`<option value=${s} .selected=${!0}>${s} (not found)</option>`:h}
      ${n.map(([l,c])=>d`<option value=${l} .selected=${l===s}>${c}</option>`)}
    </select>`)}function ni(e,i,t,{source:n,domains:r},s){return d`<mowsense-entity-picker
    id=${J(e)}
    .label=${i}
    .value=${t}
    .empty=${s.empty}
    .source=${n}
    .domains=${r}
    .exclude=${s.exclude??[]}
    .invalid=${s.invalid}
    @change=${o=>{let a=ce(o);s.exclude&&(o.target.value=""),s.onPick(a)}}
  ></mowsense-entity-picker>`}function z(e,i,t,n,r,s={}){let o=ni(i,t,e.get(i)??"",{source:n,domains:r},{invalid:!!e.problem(i),empty:s.optional,onPick:a=>e.set(i,a||null)});return de(e,i,t,s.help,o)}function tr(e,i,t,n,r){let s=ni(i,t,Be(e.get(i)??[])??"",{source:n,domains:["button","input_button"]},{invalid:!!e.problem(i),onPick:o=>{e.forget(i),e.set(i,ti(o))}});return de(e,i,t,r,s)}function K(e,i,t,n){return d`<div class="field">
    <label class="check"
      ><input
        type="checkbox"
        .checked=${er(i)}
        @change=${r=>t(r.target.checked)}
      /><span>${e}</span></label
    >
    ${n?d`<small>${n}</small>`:h}
  </div>`}function ue(e,i,t,n){return K(t,!!e.get(i),r=>e.set(i,r),n)}function Ee(e,i,t,n,r={}){let s=e.get(i)??[],o=new Map(n),a=n.filter(([u])=>!s.includes(u)),l=(u,p)=>{let f=[...s];f.splice(p,0,...f.splice(u,1)),e.set(i,f)},c=e.problem(i);return d`<div class="field">
    <label for=${J(i)}>${t}</label>
    ${s.map((u,p)=>d`<div class="row">
        <span class="grow">${r.ordered?`${p+1}. `:""}${o.get(u)??`${u} (not found)`}</span>
        ${r.ordered?d`<button type="button" aria-label="Move up" ?disabled=${p===0} @click=${()=>l(p,p-1)}>↑</button>`:h}
        <button
          type="button"
          aria-label=${`Remove ${o.get(u)??u}`}
          @click=${()=>e.set(i,s.filter(f=>f!==u))}
        >
          Remove
        </button>
      </div>`)}
    ${r.entities?ni(i,t,"",r.entities,{invalid:!!c,exclude:s,onPick:u=>e.set(i,[...s,u])}):d`<select
      id=${J(i)}
      aria-invalid=${c?"true":"false"}
      ?disabled=${!a.length}
      @change=${u=>{let p=u.target;p.value&&e.set(i,[...s,p.value]),p.value=""}}
    >
      <option value="">${a.length?"Add\u2026":r.empty??"Nothing to add"}</option>
      ${a.map(([u,p])=>d`<option value=${u}>${p}</option>`)}
    </select>`}
    ${r.help?d`<small>${r.help}</small>`:h}
    ${c?d`<span class="wrong" role="alert">${c}</span>`:h}
  </div>`}function pt(e,i,t){let n=e.get(i),r=e.problem(i),s=(o,a)=>e.set(i,a?[...n??[],o]:(n??[]).filter(l=>l!==o));return d`<fieldset class="field">
    <legend>Applies to</legend>
    ${K("Every zone",n===null,o=>e.set(i,o?null:[]))}
    ${n===null?h:t.map(o=>K(o.name,n.includes(o.id),a=>s(o.id,a)))}
    ${r?d`<span class="wrong" role="alert">${r}</span>`:h}
  </fieldset>`}function he(e,i,t,n){return de(e,i,t,n,d`<textarea
      id=${J(i)}
      spellcheck="false"
      autocapitalize="off"
      aria-invalid=${qe(e,i)}
      .value=${e.text(i,Vn(e.get(i)??[]))}
      @input=${r=>e.type(i,ce(r),Zn)}
    ></textarea>`)}function j(e,i){if(!e.dirty&&!e.error)return h;let t=e.error,n=t?.path?`${t.path.replaceAll("."," \u203A ").replaceAll("_"," ")}: `:"";return d`<div class="savebar">
    <span role="status" class=${t?"wrong":""}
      >${t?`Not saved. ${n}${t.message}`:"Unsaved changes"}</span
    >
    <button type="button" ?disabled=${e.saving} @click=${()=>e.discard()}>Discard</button>
    <button type="button" class="primary" ?disabled=${e.saving} @click=${i}>
      ${e.saving?"Saving\u2026":"Save"}
    </button>
  </div>`}var ri=class extends I{constructor(){super(...arguments);this.path="";this.alt="";this.url="";this.failed=!1;this.large=!1}static{this.properties={path:{},alt:{},url:{state:!0},failed:{state:!0},large:{state:!0}}}static{this.styles=F`
    :host {
      display: block;
    }
    button {
      display: block;
      width: 100%;
      min-height: 80px;
      max-height: 80vh;
      padding: 0;
      overflow: auto;
      color: inherit;
      font: inherit;
      background: var(--secondary-background-color, #f5f5f5);
      border: 0;
      border-radius: 6px;
      cursor: zoom-in;
    }
    button.large {
      cursor: zoom-out;
    }
    img {
      display: block;
      width: 100%;
    }
    .large img {
      width: auto;
      max-width: none;
    }
  `}willUpdate(t){t.has("path")&&this.sign(this.path)}async sign(t){[this.url,this.failed]=["",!1];try{let n=await this.hass.callWS({type:"auth/sign_path",path:`/api/mowsense/${t}`,expires:3600});t===this.path&&(this.url=this.hass.hassUrl(n.path))}catch{t===this.path&&(this.failed=!0)}}render(){return this.failed?d`<p>This picture is not available any more.</p>`:d`<button
      type="button"
      class=${this.large?"large":""}
      aria-label=${`${this.alt}. ${this.large?"Show smaller":"Show larger"}`}
      @click=${()=>this.large=!this.large}
    >
      ${this.url?d`<img src=${this.url} alt=${this.alt} loading="lazy" @error=${()=>this.failed=!0} />`:h}
    </button>`}};S("mowsense-image",ri);var pe=(e,i,t)=>d`<mowsense-image .hass=${e} .path=${i} .alt=${t}></mowsense-image>`;var ir={binary_sensor:{any_obstacle:{name:"Any obstacle",state:{on:"Obstacle",off:"Clear"}},obstacle_detected:{name:"Obstacle detected",state:{on:"Obstacle",off:"Clear"}},ready_to_mow:{name:"Ready to mow",state:{on:"Ready",off:"Not ready"}}},button:{force_mow_bypass_weather:{name:"Force mow: bypass weather and growth"},force_mow_bypass_all:{name:"Force mow: bypass all checks"},just_mow:{name:"Just mow"},mark_clean_reference:{name:"Mark clean reference"},reset_growth:{name:"Reset growth"}},image:{last_check:{name:"Last check"}},sensor:{status:{name:"Status",state:{ready:"Ready to mow",master_disabled:"MowSense is turned off",vacation_paused:"Paused for vacation",auto_mow_off:"Automatic mowing is off",start_action_missing:"No start action set",skipped_today:"Skipped today",stopped_by_person:"Stopped by a person today",obstacle_blocked_today:"Obstacle found today",vision_failed_today:"Obstacle check failed today",partial_mow_today:"Already partly mowed today",growth_below_target:"Grass is not long enough",min_interval:"Mowed too recently",outside_window:"Outside the mowing window",blockout:"Blockout or quiet hours",would_overrun_blockout:"Would run into a blockout",product_countdown:"Waiting after a lawn product",wet_lawn:"Lawn is too wet",raining:"Raining",rain_forecast:"Rain expected",frost:"Frost",weather_stale:"Weather data is missing or too old",occupied:"Lawn is occupied",occupancy_sensor_unavailable:"Occupancy sensor unavailable",session_active:"A mow is already active",mower_not_docked:"Mower is not docked",mower_unavailable:"Mower unavailable",battery_low:"Mower battery is low",battery_sensor_unavailable:"Battery sensor unavailable",vision_pending:"Waiting for the obstacle check",low_light:"Too dark for the obstacle check",passage_not_confirmed:"Passage not confirmed open"}},wetness_score:{name:"Wetness score"},predicted_growth_mm:{name:"Predicted growth"}},switch:{dry_run:{name:"Dry run"},vacation_pause:{name:"Vacation pause"},master_enable:{name:"Master enable"},auto_mow:{name:"Automatic mowing"}}};var nr=ir.sensor.status.state,Ta={checking:"Checking for obstacles",opening:"Opening passages",starting:"Starting",mowing:"Mowing",returning:"Returning",closing:"Closing passages",paused:"Paused",recharging:"Recharging",waiting_docked:"Waiting in the dock",draining:"Going home",scheduled:"Scheduled",force_bypass_weather:"Forced, bypassing weather and growth",force_bypass_all:"Forced, bypassing all checks",just_mow:"Just Mow",alert_mow_started:"The mow is starting.",alert_start_rejected:"The mow was not started. See the status of the zone.",alert_expired:"This alert is too old for that.",alert_skipped:"Skipped for today.",alert_not_saved:"The picture could not be saved, so nothing was changed.",alert_clean_saved:"Saved as clean. This alert is too old to start a mow.",alert_clean_started:"Saved as clean. The mow is starting.",alert_clean_waiting:"Saved as clean. The mow waits for the other checks.",alert_used:"This alert was already used.",alert_unknown:"This alert no longer exists.",sent:"Sent",simulated:"Simulated, because dry run is on",refused:"Refused: a mow is active, or the mower may be in the passage",failed:"Failed",camera_failed:"The camera gave no picture",connection_failed:"The Ollama server could not be reached",image_unreadable:"The camera picture could not be read",invalid_answer:"The model gave no valid answer",not_configured:"No Ollama server and model are set up. Enter them under Settings > Ollama",timeout:"It took too long",clean:"Clean",obstacle:"Obstacle",false_positive:"False positive"};function k(e){if(!e)return"";let i=e.replaceAll("_"," ");return Ta[e]??nr[e]??i.charAt(0).toUpperCase()+i.slice(1)}var Ke=e=>nr[e]??k(e),He=e=>e.map(Ke).join(", "),fe=e=>e===null?"":`${Math.round(e*100)}%`;function rr(e){return e.accepted?`The mow is starting.${e.warnings.length?` Note: ${He(e.warnings)}.`:""}`:`Not started: ${He(e.blockers)}.`}var ft=e=>Array.isArray(e)?e.filter(i=>typeof i=="string"):[];function sr(e){let{code:i,data:t,kind:n}=e,r=c=>typeof t[c]=="string"?t[c]:"",s=(...c)=>c.filter(Boolean).join(" \xB7 ");if(n==="evaluation"&&"start_type"in t){let c=He(ft(t.blockers));return{title:i==="start_accepted"?"Start accepted":"Start rejected",detail:s(k(r("start_type")),c,`by ${r("origin")}`)}}if(n==="evaluation"){let c=ft(t.all);return c.length?{title:"Not ready",detail:He(c)}:{title:"Ready to mow",detail:""}}if(n==="command")return{...{title:`Command: ${k(i).toLowerCase()}`},detail:s(k(r("result")).split(",")[0].split(":")[0],k(r("detail")))};if(n==="session")return{title:`Session: ${k(i).toLowerCase()}`,detail:k(r("reason"))};let o=typeof t.confidence=="number"?fe(t.confidence):"",a=r("switch")&&`${k(r("switch"))} ${t.on?"on":"off"}`,l=r("reason")||r("error");return{title:k(i),detail:s(a,ft(t.objects).join(", "),o,l&&k(l),He(ft(t.reasons)))}}var xa=[["dry_run","Dry run","Everything is checked and logged, but the mower and passages get no commands."],["master_enable","Master enable","Off stops every mow except Just Mow."],["vacation_pause","Vacation pause","Nothing is mowed until you turn this off, except with Just Mow."]],Ea="This sends only the start action. MowSense checks nothing, and does not open a gate for the way out or the way home. Make sure that the lawn is clear and every passage stays open.",or="This skips the weather, growth and obstacle checks. Only the global switches, occupancy, the mower and the passages are checked. Look at the lawn first.",si=class extends O{async start(i,t){let n=t==="just_mow"?{title:`Just Mow ${i.name}?`,text:Ea,confirm:"Just Mow"}:t==="force_mow_bypass_all"?{title:`Mow ${i.name} without checks?`,text:or,confirm:"Mow"}:null;n&&!await this.app.ask(n)||await this.run("zone/action",{zone_id:i.id,action:t},rr)}async useAlert(i,t){if(t==="mow_anyway"){let n=`Mow ${this.zoneName(i.zone_id)} anyway?`;if(!await this.app.ask({title:n,text:or,confirm:"Mow Anyway"}))return}await this.run("alert/action",{alert_id:i.id,action:t},n=>k(n.reply))}alertCard(i){let{snapshot:t}=i,n=t&&t.clear!==null,r=(s,o)=>d`<button type="button" ?disabled=${this.working} @click=${()=>this.useAlert(i,s)}>${o}</button>`;return d`<section class="card" data-alert=${i.id}>
      <h2>${i.simulated?"Simulated: ":""}${this.zoneName(i.zone_id)}: mow blocked</h2>
      <p>
        ${n?d`Possible obstacle: ${t.objects.join(", ")||"not named"}
              (${fe(t.confidence)}). ${t.reasoning}`:"The obstacle check failed."}
      </p>
      <small>${this.app.units.time(i.created_at)}</small>
      ${t?pe(this.app.hass,`snapshot/${t.id}`,"The picture that was checked"):h}
      ${this.app.isAdmin?d`<div class="row">
              ${i.can_start?r("mow_anyway","Mow Anyway"):h}
              ${r("skip_today","Skip Today")}
              ${t?r("mark_clean","Mark as Clean"):h}
            </div>
            <small
              >${i.can_start?"Mark as Clean saves the picture and mows if every other check passes.":"This alert is too old to start a mow. Mark as Clean only saves the picture."}</small
            >`:h}
    </section>`}sessionCard(){let{session:i,mower_state:t}=this.app.overview;if(!i)return d`<section class="card">
        <h2>Mower</h2>
        <p>${t?k(t):"Unavailable"}. No mow is active.</p>
      </section>`;let n=i.start_type===null;return d`<section class="card">
      <h2>
        ${i.simulated?"Simulated mow":n?"Manual mow":"Mow"}${i.zone_id?`: ${this.zoneName(i.zone_id)}`:""}
      </h2>
      <dl>
        <dt>Phase</dt>
        <dd>${k(i.phase)}</dd>
        <dt>Mower</dt>
        <dd>${t?k(t):"Unavailable"}</dd>
        <dt>Started</dt>
        <dd>${this.app.units.time(i.started_at)}${n?"":`, ${k(i.start_type)}`}</dd>
      </dl>
      ${i.on_hold?d`<p class="note caution">Interrupted because the lawn was occupied.</p>
            ${this.app.isAdmin?d`<div class="row">
                  <button
                    type="button"
                    class="primary"
                    ?disabled=${this.working}
                    @click=${()=>this.run("session/resume",{},({blocker:r})=>r?`Not resumed: ${Ke(r)}.`:"The mow resumes.")}
                  >
                    Resume
                  </button>
                </div>`:h}`:h}
      ${n&&!i.zone_id?this.assign(i.id,"Which zone is being mowed?"):h}
    </section>`}assign(i,t){return d`<p>${t}</p>
      ${this.app.isAdmin?d`<div class="row">
            ${this.config.zones.map(n=>d`<button
                  type="button"
                  ?disabled=${this.working}
                  @click=${()=>this.run("zone/action",{zone_id:n.id,action:"assign_manual_mow",run_id:i},`Credited to ${n.name}.`)}
                >
                  ${n.name}
                </button>`)}
          </div>`:h}`}zoneCard(i,t){let{units:n,isAdmin:r}=this.app,s=t?.blockers[0],o=t?.blockers.slice(1)??[],a=t?t.simulated_growth_mm??t.growth_mm:0,l=t?.obstacle_check;return d`<section class="card" data-zone=${i.id}>
      <h2>${i.name}</h2>
      ${t?d`<p class="note ${s?"caution":"good"}">
              <strong>${s?Ke(s):"Ready to mow"}</strong>
              ${o.length?d`<br /><small>Also: ${o.map(Ke).join(", ")}</small>`:h}
            </p>
            <dl>
              <dt>Next mow</dt>
              <dd>${n.time(t.next_mow,"Not planned")}${t.next_mow?" (estimate)":""}</dd>
              <dt>Growth</dt>
              <dd>
                ${n.show(a,"length")} of ${n.text(t.growth_target_mm,"length")}
                <meter
                  aria-label="Growth compared with the target"
                  min="0"
                  max=${t.growth_target_mm}
                  .value=${Math.min(a,t.growth_target_mm)}
                ></meter>
                ${t.simulated_growth_mm===null?h:d`<small>after simulated mows</small>`}
              </dd>
              <dt>Wetness</dt>
              <dd>${t.wetness} of 100</dd>
              <dt>Last mow</dt>
              <dd>${n.time(t.last_mow,"Not recorded")}</dd>
              <dt>Obstacles</dt>
              <dd>
                ${t.obstacle_check_enabled?l?`${l.obstacle===null?"Check failed":l.obstacle?l.objects.join(", ")||"Found":"Clear"}, ${n.time(l.checked_at)}`:"Not checked yet":"Not checked: no camera and area"}
              </dd>
              ${t.product_until?d`<dt>Don't mow until</dt>
                    <dd>${n.time(t.product_until)}</dd>`:h}
            </dl>
            ${Object.keys(t.weather_fallbacks).length?d`<small
                  >Local sensors without a value: ${Object.keys(t.weather_fallbacks).map(k).join(", ")}.
                  Weather data is used instead.</small
                >`:h}`:d`<p class="muted">Not evaluated yet.</p>`}
      ${r?this.controls(i,!!t?.skipped_today):h}
    </section>`}controls(i,t){let n=i.start_action.length>0,r=(s,o)=>d`<button type="button" ?disabled=${!n||this.working} @click=${()=>this.start(i,s)}>
        ${o}
      </button>`;return d`${K("Automatic mowing",i.auto_mow,s=>this.setSwitch("auto_mow",s,i.id),n?void 0:"Mowing is not possible without a start action.")}
      ${n?h:d`<div class="row">
            <button type="button" class="primary" @click=${()=>this.setUpStart(i)}>Set the start action</button>
          </div>`}
      <div class="row">
        ${r("force_mow_bypass_weather","Force mow: bypass weather and growth")}
        ${r("force_mow_bypass_all","Force mow: bypass all checks")} ${r("just_mow","Just Mow")}
        <button
          type="button"
          ?disabled=${t||this.working}
          @click=${()=>this.run("zone/action",{zone_id:i.id,action:"skip_today"},`${i.name} is skipped today.`)}
        >
          ${t?"Skipped today":"Skip today"}
        </button>
      </div>
      <small>Just Mow does not open a gate, not even for the way home.</small>`}async setSwitch(i,t,n){let r={switch:i,on:t,...n?{zone_id:n}:{}};await this.run("switch/set",r)}async setUpStart(i){await this.app.selectZone(i.id)&&this.app.open("zones","start_action")}calculated(){let{overview:i,units:t,isAdmin:n}=this.app;if(!this.config.zones.length)return h;let r=Object.values(i.zones).flatMap(s=>s?[s.evaluated_at]:[]);return d`<div class="row" data-calculated>
      <span class="grow">
        Growth, wetness and next mow calculated: ${t.time(r.sort().at(-1)??null,"Not yet")}
        <br /><small>Updated every 5 minutes and after changes. Growth is added once an hour.</small>
      </span>
      ${n?d`<button
            type="button"
            ?disabled=${this.working}
            @click=${()=>this.run("evaluate",{},"Every zone was updated.")}
          >
            Update all zones now
          </button>`:h}
    </div>`}content(){let{overview:i,units:t,isAdmin:n}=this.app;return d`
      ${i.switches.dry_run?d`<p class="note caution" role="status">
            <strong>Dry run is on.</strong> MowSense simulates every mow. Your mower and passages get no
            commands.
          </p>`:h}
      ${i.alerts.map(r=>this.alertCard(r))} ${this.calculated()}
      <div class="cards">
        ${this.sessionCard()}
        <section class="card">
          <h2>Switches</h2>
          <fieldset class="stack" ?disabled=${!n}>
            ${xa.map(([r,s,o])=>K(s,i.switches[r],a=>this.setSwitch(r,a),o))}
          </fieldset>
          ${this.viewOnly()}
        </section>
        ${i.unassigned_runs.map(r=>d`<section class="card">
              <h2>Which zone was mowed?</h2>
              ${this.assign(r.id,`The mower was started by hand and mowed for ${r.minutes} min, until ${t.time(r.ended_at)}.`)}
            </section>`)}
        ${this.config.zones.map(r=>this.zoneCard(r,i.zones[r.id]))}
      </div>
      ${this.config.zones.length?h:this.zonePicker()}
      <small>Obstacle detection is a convenience, not a safety device. Never rely on it to protect people, pets or property.</small>
    `}};S("mowsense-overview",si);var me=["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"];function mt(e){let[i=0,t=0]=e.split(":").map(Number);return i*60+t}var Ce=e=>e.slice(0,5);function ar(e,i){let t=me.map(()=>[]),n=(r,s,o,a,l)=>{let[c,u]=[mt(a),mt(l)];if(u>c){t[r].push({kind:s,label:o,from:c,to:u});return}t[r].push({kind:s,label:o,from:c,to:1440}),u>0&&t[(r+1)%7].push({kind:s,label:o,from:0,to:u})};me.forEach((r,s)=>{let o=i.windows[s];if(o){let{start:l,latest_start:c}=o,u=`May start ${Ce(l)}\u2013${Ce(c)}`;t[s].push({kind:"window",label:u,from:mt(l),to:mt(c)})}let a=e.quiet_hours;if(a){let l=`Quiet hours ${Ce(a.start)}\u2013${Ce(a.end)}`;n(s,"quiet",l,a.start,a.end)}});for(let r of e.blockouts){if(r.zone_ids&&!r.zone_ids.includes(i.id))continue;let s=`${r.name} ${Ce(r.start)}\u2013${Ce(r.end)}`;for(let o of r.weekdays)n(o,"blockout",s,r.start,r.end)}return t}function gt(e){let{windows:i}=e.value,t=()=>e.set("windows",i.map(n=>n&&{...i.find(Boolean)??n}));return d`<div class="stack" data-windows>
    ${me.map((n,r)=>{let s=`windows.${r}`,o=i[r]!==null;return d`<div class="row">
        <div class="grow">
          ${K(n,o,a=>e.set(s,a?{start:"10:00:00",latest_start:"15:00:00"}:null))}
        </div>
        ${o?d`<div class="grow">${ee(e,`${s}.start`,"Preferred start")}</div>
              <div class="grow">${ee(e,`${s}.latest_start`,"Latest start")}</div>`:d`<span class="grow muted">No mowing</span>`}
      </div>`})}
    ${i.filter(Boolean).length>1?d`<div class="row">
          <button type="button" @click=${t}>Use the first day's times for all days</button>
        </div>`:h}
  </div>`}var lr=[["kentucky_bluegrass","Kentucky bluegrass"],["perennial_ryegrass","Perennial ryegrass"],["tall_fescue","Tall fescue"],["fine_fescue","Fine fescue"],["cool_season_mix","Cool-season mix"],["bermuda","Bermuda / couch"],["zoysia","Zoysia"],["st_augustine","St. Augustine / buffalo"],["kikuyu","Kikuyu"],["centipede","Centipede"]],Ca=[["full_sun","Full sun"],["part_shade","Part shade"],["shade","Shade"]],Na=`# A script that mows this zone:
- action: script.mow_front_lawn

# Or choose the zone, then start the mower:
- action: select.select_option
  target:
    entity_id: select.my_mower_zone
  data:
    option: "{{ zone_name }}"
- action: lawn_mower.start_mowing
  target:
    entity_id: "{{ mower_entity_id }}"`,oi=class extends O{constructor(){super(...arguments);this.draft=new M(this);this.fresh=new M(this);this.adding=!1;this.way=null;this.days=new M(this)}get form(){return this.adding?this.fresh:this.draft}async add(){let{name:t,preset:n}=this.fresh.value,r={preset:n,...this.app.data.presets[n]},s="";await this.fresh.save(async()=>{s=(await this.app.call("zone/save",{changes:{name:t,turf:r}})).id})&&(this.adding=!1,await this.app.selectZone(s),this.app.open("zones","start_action"),this.app.notify(`${t} was added. Now choose how the mower starts in it, under Start action.`))}async save(t){let{changes:n}=this.draft;await this.draft.save(()=>this.app.call("zone/save",{item_id:t.id,changes:n}))&&this.app.notify("Saved.")}async deleteItem(t){await this.app.ask({title:`Delete ${t.name}?`,text:"Its settings and mowing records are deleted, and so are occupancy rules and blockouts that apply only to this zone.",confirm:"Delete"})&&await this.run("zone/delete",{item_id:t.id},`${t.name} was deleted.`)}async move(t,n){let r=this.config.zones.map(o=>o.id),s=r.indexOf(t.id);r.splice(s+n,0,...r.splice(s,1)),await this.run("zone/reorder",{zone_ids:r})}addCard(){return d`<section class="card">
      <h2>Add a zone</h2>
      <div class="grid">
        ${U(this.fresh,"name","Name",{placeholder:"Front lawn"})}
        ${L(this.fresh,"preset","Grass type",lr)}
      </div>
      <div class="row">
        <button type="button" class="primary" ?disabled=${this.fresh.saving} @click=${()=>this.add()}>Add zone</button>
        <button
          type="button"
          @click=${()=>{this.adding=!1,this.requestUpdate()}}
        >
          Cancel
        </button>
      </div>
      ${this.fresh.error&&!["name","preset"].includes(this.fresh.error.path)?d`<p class="wrong" role="alert">${this.fresh.error.message}</p>`:h}
    </section>`}next(t){let n=this.app.overview.zones[t.id];if(!n)return h;let{units:r}=this.app;return d`<p data-next>
      Next mow: <strong>${r.time(n.next_mow,"Not planned")}</strong>
      <small>Estimate from ${r.time(n.evaluated_at)}. It follows a few seconds after you save.</small>
    </p>`}general(t){let n=this.app.overview.zones[t.id];return d`<section class="card">
      <h2>General</h2>
      <div class="grid">
        ${U(this.draft,"name","Name")}
        ${_(this.draft,"typical_duration_min","Typical duration",{unit:"min",help:"Time the mower needs for the whole zone. Set it accurately: a run below 70% of it counts as partial."})}
      </div>
      ${n?.measured_duration?d`<p class="muted">
            Measured from recent full mows: ${n.typical_duration_min} min, which is used instead. Entering a
            new value clears the measurements.
          </p>`:h}
      ${n&&n.partial_runs>=3?d`<p class="note caution" data-hint="partial">
            The last ${n.partial_runs} runs were all partial. Check whether the typical duration is too long.
          </p>`:h}
    </section>`}turf(){let{units:t,data:n}=this.app,{turf:r}=this.draft.value,s=r.growth_target_mm??r.target_cut_height_mm*n.growth_target_ratio,o=r.target_cut_height_mm*n.growth_warning_ratio,a={kind:"length",units:t},l={kind:"temperature",units:t},c=u=>{let p=n.presets[u??""];p&&(this.draft.forget("turf."),this.draft.set("turf",{...this.draft.value.turf,...p}))};return d`<section class="card">
      <h2>Turf</h2>
      <div class="grid">
        ${L(this.draft,"turf.preset","Grass type",[...lr,["custom","Custom"]],{onPick:c,help:"Fills in starting estimates, which you can change."})}
        ${_(this.draft,"turf.target_cut_height_mm","Target cut height",{quantity:a})}
        ${_(this.draft,"turf.growth_target_mm","Growth target",{quantity:a,optional:!0,placeholder:String(t.show(r.target_cut_height_mm*n.growth_target_ratio,"length")),help:"Mow after this much growth. Leave empty for 30% of the cut height."})}
        ${L(this.draft,"turf.exposure","Sun",Ca)}
        ${ue(this.draft,"turf.irrigated","Irrigated","The soil never gets dry.")}
      </div>
      ${s>o?d`<p class="note caution" data-hint="growth-target">
            The growth target is more than half of the cut height. One cut would then remove more than a third of the
            leaf, which weakens the grass.
          </p>`:h}
      <details>
        <summary>Growth model</summary>
        <div class="grid">
          ${_(this.draft,"turf.peak_mm_per_day","Peak growth per day",{quantity:a})}
          ${_(this.draft,"turf.t_base","Growth starts at",{quantity:l})}
          ${_(this.draft,"turf.t_opt","Grows best at",{quantity:l})}
          ${_(this.draft,"turf.t_max","Growth stops at",{quantity:l})}
          ${_(this.draft,"growth_scale","Growth scale",{help:"Above 1 if the zone grows faster than predicted."})}
          ${_(this.draft,"drying_scale","Drying scale",{help:"Above 1 if the zone dries faster than predicted."})}
        </div>
      </details>
    </section>`}schedule(){return d`<section class="card">
      <h2>Schedule</h2>
      <div class="grid">
        ${_(this.draft,"min_interval_days","Minimum interval",{unit:"days"})}
        ${_(this.draft,"max_interval_days","Maximum interval",{unit:"days",help:"Mow after this time, whatever the growth. 0 turns it off. Dormant winter turf may need a longer interval, or 0."})}
      </div>
      ${gt(this.draft)}
    </section>`}action(t){let n=this.draft.value.start_action,r=this.way?.zone===t.id?this.way.yaml:n.length>0&&!Be(n);return d`<section class="card" id="start_action">
      <h2>Start action</h2>
      ${t.start_action.length?h:d`<p class="note caution">
            Without a start action this zone cannot be mowed. MowSense does not guess one, because
            <code>lawn_mower.start_mowing</code> cannot choose a zone.
          </p>`}
      <div class="field">
        <label for="way">How does the mower start in this zone?</label>
        <select
          id="way"
          @change=${s=>{this.way={zone:t.id,yaml:s.target.value==="yaml"},this.requestUpdate()}}
        >
          <option value="button" .selected=${!r}>Press a button entity</option>
          <option value="yaml" .selected=${r}>Run Home Assistant actions (YAML)</option>
        </select>
      </div>
      ${r?d`${he(this.draft,"start_action","Home Assistant actions (YAML)",d`Must start the mower in this zone only. You can build it in an automation, choose “Edit in YAML” and
                copy the actions. Variables: <code>zone_id</code>, <code>zone_name</code>,
                <code>mower_entity_id</code>, <code>reason</code>.`)}
            <details ?open=${!t.start_action.length}>
              <summary>Examples</summary>
              <pre>${Na}</pre>
              <small>Use one of them, with your own entities.</small>
            </details>`:d`${tr(this.draft,"start_action","Button",this.app,"Must start the mower in this zone only. Many mowers have such a button for each zone or saved task.")}
          ${n.length&&!Be(n)?d`<p class="note caution">This zone runs other actions now. Choosing a button replaces them.</p>`:h}`}
    </section>`}records(t){let n=this.app.overview.zones[t.id],{units:r}=this.app,s=n?.last_run,o=(a,l,c={})=>this.run("zone/action",{zone_id:t.id,action:a,...c},l);return d`<section class="card">
        <h2>Mowing record</h2>
        <dl>
          <dt>Last full mow</dt>
          <dd>${r.time(n?.last_mow??null,"Not recorded")}</dd>
          <dt>Latest run</dt>
          <dd>${s?`${r.time(s.ended_at)}, ${s.minutes} min, ${s.full?"full":"partial"}`:"None"}</dd>
        </dl>
        <div class="row">
          <button type="button" ?disabled=${this.working} @click=${()=>o("record_full_mow","Recorded as a full mow.")}>
            Record as Full Mow
          </button>
          <button type="button" ?disabled=${this.working} @click=${()=>o("reset_growth","Growth was reset.")}>
            Reset growth
          </button>
        </div>
        <small>
          Record as Full Mow counts the latest run as full and uses its duration. Reset growth counts as a mow now and
          does not change the duration.
        </small>
      </section>
      <section class="card">
        <h2>Don't-mow countdown</h2>
        <p>
          ${n?.product_until?`Not mowed until ${r.time(n.product_until)}.`:"Use this after you applied a product that needs time on the lawn."}
        </p>
        <div class="row">
          <div class="grow">${_(this.days,"days","Duration",{unit:"days"})}</div>
          <button
            type="button"
            ?disabled=${this.working}
            @click=${()=>{this.days.problem("days")||o("log_product","The countdown has started.",{days:this.days.value.days})}}
          >
            Log product
          </button>
          <button
            type="button"
            ?disabled=${this.working||!n?.product_until}
            @click=${()=>o("clear_product","The countdown was cleared.")}
          >
            Clear
          </button>
        </div>
      </section>`}order(t){let{zones:n}=this.config,r=n.indexOf(t);return d`<div class="row">
      ${n.length>1?d`<button type="button" ?disabled=${r===0||this.working} @click=${()=>this.move(t,-1)}>Move up</button>
            <button type="button" ?disabled=${r===n.length-1||this.working} @click=${()=>this.move(t,1)}>
              Move down
            </button>
            <small class="grow">The order decides between zones that are equally due.</small>`:h}
      <button type="button" class="danger" ?disabled=${this.working} @click=${()=>this.deleteItem(t)}>Delete zone</button>
    </div>`}content(){let{zone:t,isAdmin:n}=this.app;this.fresh.load("new",{name:"",preset:"cool_season_mix"}),this.days.load("days",{days:3}),t&&this.draft.load(t.id,t);let r=this.config.passages.map(s=>[s.id,s.name]);return d`
      ${this.config.zones.length?this.zonePicker():h} ${this.viewOnly()}
      ${n?this.adding||!t?this.addCard():d`<div class="row">
              <button
                type="button"
                @click=${async()=>{if(this.draft.dirty)return this.app.notify("Save or discard your changes first.",!0);this.fresh.discard(),this.adding=!0,this.requestUpdate()}}
              >
                Add a zone
              </button>
            </div>`:h}
      ${t&&!this.adding?d`<fieldset class="stack" ?disabled=${!n}>
              ${this.next(t)} ${this.general(t)} ${this.action(t)} ${this.turf()} ${this.schedule()}
              <section class="card">
                <h2>Route</h2>
                ${Ee(this.draft,"passage_ids","Passages between the dock and this zone",r,{ordered:!0,empty:"No other passages",help:"Opened before departure, in this order. Add passages on the Passages page."})}
              </section>
            </fieldset>
            ${n?d`${this.records(t)} ${this.order(t)}`:h}
            ${j(this.draft,()=>this.save(t))}`:h}
    `}};S("mowsense-zones",oi);function ai(e,i){let t=n=>Number(Math.min(1,Math.max(0,n)).toFixed(4));return[t(e),t(i)]}function Oa(e,i,t,n){let[r,s,o,a,l,c]=[e[0]*n,e[1],i[0]*n,i[1],t[0]*n,t[1]],[u,p]=[l-o,c-a],f=u*u+p*p,v=f?Math.min(1,Math.max(0,((r-o)*u+(s-a)*p)/f)):0;return Math.hypot(r-o-v*u,s-a-v*p)}function cr(e,i,t){if(e.length<3)return[...e,i];let n=0,r=1/0;return e.forEach((s,o)=>{let a=Oa(i,s,e[(o+1)%e.length],t);a<r&&([n,r]=[o,a])}),[...e.slice(0,n+1),i,...e.slice(n+1)]}function vt(e,i,t){return(i[0]-e[0])*(t[1]-e[1])-(i[1]-e[1])*(t[0]-e[0])}function dr(e){let i=e.length;for(let t=0;t<i;t++)for(let n=t+2;n<i;n++){if(t===0&&n===i-1)continue;let[r,s]=[e[t],e[t+1]],[o,a]=[e[n],e[(n+1)%i]];if(vt(r,s,o)*vt(r,s,a)<0&&vt(o,a,r)*vt(o,a,s)<0)return!0}return!1}var ur=4,yt=.005,La={ArrowLeft:[-yt,0],ArrowRight:[yt,0],ArrowUp:[0,-yt],ArrowDown:[0,yt]},li=class extends O{constructor(){super(...arguments);this.draft=new M(this);this.frame=null;this.mask="";this.loading=!1;this.loads=0;this.shownCamera=null;this.selected=-1;this.dragging=-1;this.undo=[];this.references=null;this.shownZone="";this.referencesAt=-1;this.test=null;this.stopTest=null}static{this.styles=[Y,F`
      .drawing {
        position: relative;
        line-height: 0;
      }
      .drawing img,
      .preview {
        display: block;
        width: 100%;
        border-radius: 6px;
      }
      .drawing svg {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        cursor: crosshair;
      }
      polygon {
        fill: rgba(255, 214, 0, 0.25);
        stroke: #ffd600;
        stroke-width: 2px;
        vector-effect: non-scaling-stroke;
      }
      .crossing polygon {
        fill: rgba(219, 68, 55, 0.3);
        stroke: #db4437;
      }
      .handle {
        position: absolute;
        width: 36px;
        height: 36px;
        min-height: 0;
        padding: 0;
        transform: translate(-50%, -50%);
        border: 0;
        background: transparent;
        cursor: grab;
        touch-action: none;
      }
      .handle::after {
        content: "";
        position: absolute;
        inset: 10px;
        border: 2px solid #fff;
        border-radius: 50%;
        background: #212121;
      }
      .handle[aria-pressed="true"] {
        box-shadow: none;
      }
      .handle[aria-pressed="true"]::after {
        inset: 7px;
        background: #03a9f4;
      }
    `]}get form(){return this.draft}disconnectedCallback(){super.disconnectedCallback(),this.stopTest?.()}willUpdate(t){let{zone:n,overview:r}=this.app;if(!n)return;n.id!==this.shownZone&&(this.shownZone=n.id,this.stopTest?.(),[this.shownCamera,this.frame,this.mask,this.references,this.test]=[null,null,"",null,null],[this.selected,this.undo,this.referencesAt]=[-1,[],-1]);let{camera_entity_id:s,polygon:o,vision:a}=n;this.draft.load(n.id,{camera_entity_id:s,polygon:o,vision:a});let l=this.draft.value.camera_entity_id;this.app.isAdmin&&l!==this.shownCamera&&([this.shownCamera,this.frame,this.mask,this.loading]=[l,null,"",!1],this.loads++,l&&this.loadFrame());let c=r.zones[n.id]?.references??0;c!==this.referencesAt&&(this.referencesAt=c,this.loadReferences())}async loadReferences(){let t=this.shownZone,n=this.frame?{frame_size:[this.frame.width,this.frame.height]}:{},r=await this.run("references/list",{zone_id:t,...n});r&&t===this.shownZone&&(this.references=r),this.requestUpdate()}async loadFrame(t=[]){let{camera_entity_id:n}=this.draft.value;if(!n)return;let r=++this.loads;this.loading=!0;let s=await this.run("polygon/preview",{camera_entity_id:n,polygon:t});r===this.loads&&(this.loading=!1,this.requestUpdate(),s&&(t.length?this.mask=s.image:(this.frame=s,this.loadReferences())))}async save(t){let{changes:n}=this.draft;await this.draft.save(()=>this.app.call("zone/save",{item_id:t.id,changes:n}))&&this.app.notify("Saved.")}change(t,n=!0){n&&this.undo.push(this.draft.value.polygon),this.mask="",this.draft.set("polygon",t)}pointAt(t){let n=this.renderRoot.querySelector(".drawing").getBoundingClientRect();return ai((t.clientX-n.left)/n.width,(t.clientY-n.top)/n.height)}addPoint(t){let n=this.pointAt(t),r=cr(this.draft.value.polygon,n,this.frame.width/this.frame.height);this.change(r),this.selected=r.indexOf(n)}moveTo(t,n){this.change(this.draft.value.polygon.map((r,s)=>s===t?n:r),!1)}grab(t,n){t.target.setPointerCapture(t.pointerId),this.undo.push(this.draft.value.polygon),this.dragging=this.selected=n,this.requestUpdate()}nudge(t,n){if(t.key==="Delete")return this.removePoint(n);let r=La[t.key],s=this.draft.value.polygon[n];!r||!s||(t.preventDefault(),this.undo.push(this.draft.value.polygon),this.moveTo(n,ai(s[0]+r[0],s[1]+r[1])))}removePoint(t){this.selected=-1,this.change(this.draft.value.polygon.filter((n,r)=>r!==t))}drawing(t){let{polygon:n}=this.draft.value,r=n.map(([o,a])=>`${o*t.width},${a*t.height}`).join(" "),s=dr(n);return d`
      <div class="drawing ${s?"crossing":""}">
        <img src=${t.image} alt="Current camera picture" />
        <svg
          viewBox="0 0 ${t.width} ${t.height}"
          preserveAspectRatio="none"
          role="presentation"
          @click=${o=>this.addPoint(o)}
        >
          ${Ii`<polygon points=${r}></polygon>`}
        </svg>
        ${n.map(([o,a],l)=>d`<button
              type="button"
              class="handle"
              style="left: ${o*100}%; top: ${a*100}%"
              aria-label="Point ${l+1}"
              aria-pressed=${l===this.selected?"true":"false"}
              @focus=${()=>{this.selected=l,this.requestUpdate()}}
              @pointerdown=${c=>this.grab(c,l)}
              @pointermove=${c=>{this.dragging===l&&this.moveTo(l,this.pointAt(c))}}
              @pointerup=${()=>this.dragging=-1}
              @pointercancel=${()=>this.dragging=-1}
              @keydown=${c=>this.nudge(c,l)}
            ></button>`)}
      </div>
      <small>
        Tap the picture to add a point, and drag points to move them. With the keyboard, use the arrow keys and Delete.
      </small>
      ${s?d`<p class="wrong" role="alert">The outline crosses itself. Move a point to fix it.</p>`:h}
      <div class="row">
        <button
          type="button"
          ?disabled=${!this.undo.length}
          @click=${()=>{this.selected=-1,this.change(this.undo.pop(),!1)}}
        >
          Undo
        </button>
        <button type="button" ?disabled=${this.selected<0} @click=${()=>this.removePoint(this.selected)}>
          Remove point
        </button>
        <button type="button" ?disabled=${!n.length} @click=${()=>this.change([])}>Clear</button>
        <button type="button" ?disabled=${n.length<3||s||this.loading} @click=${()=>this.loadFrame(n)}>
          Preview mask
        </button>
      </div>
      ${this.mask?d`<img class="preview" src=${this.mask} alt="Mask preview: everything outside the area is dark" />
            <small>This is what the model sees of the current picture.</small>`:h}
    `}area(){let{camera_entity_id:t,polygon:n}=this.draft.value,r=this.draft.problem("polygon");return d`<section class="card">
      <h2>Camera and area</h2>
      ${z(this.draft,"camera_entity_id","Camera",this.app,["camera"],{optional:"No camera",help:"Zones without a camera and an area are mowed without an obstacle check."})}
      ${this.app.isAdmin?t?d`<div class="row">
                <button type="button" ?disabled=${this.loading} @click=${()=>this.loadFrame()}>
                  ${this.loading?"Loading\u2026":this.frame?"New picture":"Show picture"}
                </button>
                <span class="muted">${n.length?`${n.length} points`:"No area is set yet"}</span>
              </div>
              ${this.frame?this.drawing(this.frame):h}`:h:d`<p>${n.length?`An area with ${n.length} points is set.`:"No area is set."}</p>`}
      ${r?d`<p class="wrong" role="alert">${r}</p>`:h}
    </section>`}settings(){return d`<section class="card">
      <h2>Obstacle check</h2>
      <div class="grid">
        ${L(this.draft,"vision.failure_policy","If a check fails",[["fail_closed","Do not mow today"],["fail_open","Mow anyway"]],{help:"For example if the camera or the Ollama server does not answer."})}
        ${_(this.draft,"vision.confidence_threshold","Confidence needed",{unit:"%",factor:.01,help:"A less certain \u201Cclear\u201D counts as an obstacle."})}
        ${_(this.draft,"vision.min_sun_elevation","Lowest sun",{unit:"\xB0 above the horizon"})}
        ${_(this.draft,"vision.min_brightness","Darkest picture",{unit:"of 255",help:"Mean brightness inside the area."})}
      </div>
    </section>`}async changeReferences(t,n,r){await this.run(`references/${t}`,{...n},r),await this.loadReferences()}referenceCard(t){let{isAdmin:n,units:r,hass:s}=this.app,o=this.references,a=t.camera_entity_id!==null&&t.polygon.length>0,l=async c=>{await this.app.ask({title:"Delete this reference?",text:"Checks will no longer compare the lawn with this picture.",confirm:"Delete"})&&await this.changeReferences("delete",{reference_id:c.id},"The reference was deleted.")};return d`<section class="card">
      <h2>Clean references</h2>
      <p class="muted">
        Pictures of the lawn without obstacles, which the model compares with the current one. Use 2 to
        ${ur}, in different light. Look at them closely: a picture with an obstacle can hide a real one.
      </p>
      ${o&&o.length<2?d`<p class="note caution" data-hint="references">
            ${o.length?"There is only 1 reference.":"There are no references."} Add at least 2 for reliable checks.
          </p>`:h}
      <div class="cards">
        ${(o??[]).map(c=>d`<div class="stack" data-reference=${c.id}>
              ${pe(s,`reference/${c.id}`,`Clean reference of ${r.time(c.at)}`)}
              <small>${r.time(c.at)}, ${c.width} × ${c.height}${c.pinned?", pinned":""}</small>
              ${c.mismatched?d`<p class="note bad" data-hint="mismatched">
                    Not used: its shape differs from the current camera picture. Delete it and add a new one.
                  </p>`:h}
              ${n?d`<div class="row">
                    <button
                      type="button"
                      ?disabled=${this.working}
                      @click=${()=>this.changeReferences("pin",{reference_id:c.id,pinned:!c.pinned},c.pinned?"Unpinned.":"Pinned. New references will not replace it.")}
                    >
                      ${c.pinned?"Unpin":"Pin"}
                    </button>
                    <button type="button" class="danger" ?disabled=${this.working} @click=${()=>l(c)}>Delete</button>
                  </div>`:h}
            </div>`)}
      </div>
      ${n?d`<div class="row">
              <button
                type="button"
                ?disabled=${!a||this.working}
                @click=${()=>this.changeReferences("capture",{zone_id:t.id},"The reference was saved.")}
              >
                Mark the lawn as clean now
              </button>
            </div>
            <small>
              ${a?`Takes a new picture and never starts a mow. With ${ur} references, it replaces the most similar one that is not pinned.`:"Save a camera and an area first."}
            </small>`:h}
    </section>`}async runTest(t){this.stopTest?.();let n=!0,r=null,s=()=>{n=!1,this.stopTest=null,r?.()};this.stopTest=s,this.test={state:"running"},this.requestUpdate();try{r=await this.app.hass.connection.subscribeMessage(o=>{n&&(this.test=o,this.requestUpdate(),(o.state==="done"||o.state==="error")&&s())},{type:"mowsense/vision/test",zone_id:t.id}),n||r()}catch(o){if(!n)return;let a=o.message??"The test could not be started.";this.test={state:"error",error:null,text:a},s(),this.requestUpdate()}}testCard(t){let{test:n}=this,{ollama:r}=this.config,s=t.camera_entity_id!==null&&t.polygon.length>0,o=n?.state==="queued"||n?.state==="running";return d`<section class="card">
      <h2>Test</h2>
      ${r.url&&r.model?h:d`<div class="note caution" data-hint="ollama">
            <p>Obstacle checks need an Ollama server and a model. ${r.url?"No model is chosen yet.":"No server is set up yet."}</p>
            <div class="row">
              <button type="button" @click=${()=>this.app.open("settings","ollama")}>Open the Ollama settings</button>
            </div>
          </div>`}
      <div class="row">
        <button type="button" class="primary" ?disabled=${!s||o} @click=${()=>this.runTest(t)}>
          Test Vision Now
        </button>
        ${o?d`<button
              type="button"
              @click=${()=>{this.stopTest?.(),this.test=null,this.requestUpdate()}}
            >
              Cancel
            </button>`:h}
      </div>
      <small>
        ${s?"Checks the lawn with the saved settings. It never starts a mow and does not change the obstacle state.":"Save a camera and an area first."}
      </small>
      <div role="status" data-test=${n?.state??""}>
        ${n?n.state==="queued"?"Queued: another check is running.":n.state==="running"?"Running\u2026":n.state==="error"?d`<p class="note bad">${n.text}</p>`:d`<div class="stack">
                    <p class="note ${n.status==="clear"?"good":"caution"}">
                      <strong>${n.status==="obstacle"?"Not clear":k(n.status)}</strong>${n.confidence===null?"":` (${fe(n.confidence)})`}${n.objects.length?`: ${n.objects.join(", ")}`:""}.
                      ${n.reasoning} ${n.error?`${k(n.error)}.`:""}
                    </p>
                    ${n.model?d`<small>${n.model}, ${((n.latency_ms??0)/1e3).toFixed(1)} s</small>`:h}
                    ${n.image?d`<img class="preview" src=${n.image} alt="The picture that was checked" />`:h}
                  </div>`:h}
      </div>
    </section>`}content(){let{zone:t,isAdmin:n}=this.app;return t?d`
      ${this.zonePicker()} ${this.viewOnly()}
      <p class="note caution">
        Obstacle detection is a convenience, not a safety device. Never rely on it to protect people, pets or property.
      </p>
      <fieldset class="stack" ?disabled=${!n}>${this.area()} ${this.settings()}</fieldset>
      ${this.referenceCard(t)} ${n?this.testCard(t):h}
      ${j(this.draft,()=>this.save(t))}
    `:this.zonePicker()}};S("mowsense-camera",li);var Ne=class extends O{constructor(){super(...arguments);this.draft=new M(this);this.chosen=null}get form(){return this.draft}async choose(t){if(this.draft.dirty){let n={title:"Discard changes?",text:"They are not saved.",confirm:"Discard"};if(!await this.app.ask(n))return}this.chosen=t,this.draft.reset(t,this.source(t)),this.requestUpdate()}source(t){return this.items().find(n=>n.id===t)??{id:"",...this.blank()}}async save(){let t=this.chosen==="",{id:n,...r}=this.draft.value,s=t?{changes:r}:{item_id:this.chosen,changes:this.draft.changes},o="";await this.draft.save(async()=>{o=(await this.app.call(`${this.command}/save`,s)).id})&&(t&&(this.chosen=o,this.draft.reset(o,{...this.draft.value,id:o})),this.app.notify("Saved."),this.requestUpdate())}async deleteItem(t){let n={title:`Delete ${t.name}?`,text:this.deleteText(t),confirm:"Delete"};if(!await this.app.ask(n))return;let r={item_id:t.id};await this.run(`${this.command}/delete`,r,`${t.name} was deleted.`)!==void 0&&(this.chosen=null),this.requestUpdate()}deleteText(t){return"This cannot be undone."}extra(t){return h}content(){let t=this.items(),n=t.find(a=>a.id===this.chosen);this.chosen===null&&t[0]&&(this.chosen=t[0].id);let r=this.chosen,s=n??t.find(a=>a.id===r);r!==null&&s&&this.draft.load(r,s);let o=r!==null&&(s||r===this.draft.value?.id);return d`
      ${this.intro()} ${this.viewOnly()}
      <div class="row" role="group" aria-label=${this.noun}>
        ${t.map(a=>d`<button
              type="button"
              aria-pressed=${a.id===r?"true":"false"}
              @click=${()=>this.choose(a.id)}
            >
              ${a.name}
            </button>`)}
        ${this.app.isAdmin?d`<button type="button" aria-pressed=${r===""?"true":"false"} @click=${()=>this.choose("")}>
              + Add ${this.noun}
            </button>`:t.length?h:d`<span class="muted">There are none.</span>`}
      </div>
      ${o?d`<fieldset class="stack" ?disabled=${!this.app.isAdmin}>${this.fields(this.draft.value)}</fieldset>
            ${s&&this.app.isAdmin?d`${this.extra(s)}
                  <div class="row">
                    <button type="button" class="danger" ?disabled=${this.working} @click=${()=>this.deleteItem(s)}>
                      Delete ${this.noun}
                    </button>
                  </div>`:h}
            ${j(this.draft,()=>this.save())}`:h}
    `}};var Ia=[["keep_open","Keep open"],["open_before_departure","Close, and open before departure"],["stay_closed","Stay closed"]],ci=class extends Ne{constructor(){super(...arguments);this.command="passage";this.noun="passage"}items(){return this.config.passages}blank(){return{name:"",cover_entity_id:"",contact_entity_id:null,contact_inverted:!1,mower_passed_entity_id:null,open_timeout_s:60,transit_close_delay_s:300,docked_close_delay_s:120,charging:"keep_open",pre_open_battery:80,open_when_unavailable:!1}}intro(){return d`<p class="muted">
      Gates and doors that MowSense opens for the mower. Choose the passages of each zone on the Zones page.
    </p>`}charging(t){let n=this.config.mowers[0]?.battery_entity_id;switch(t.charging){case"keep_open":return d`<p class="note" data-hint="charging">The passage may stand open for up to 3 hours while the mower charges.</p>`;case"open_before_departure":return d`<div class="grid">
            ${_(this.draft,"pre_open_battery","Open at battery level",{unit:"%"})}
          </div>
          <p class="note ${n?"":"caution"}" data-hint="charging">
            The level must be below the one at which your mower continues by itself, or the mower may meet a closed
            passage. From then on the passage stands open until the mower has left.
            ${n?"While the battery sensor is unavailable, the passage stays open.":d`<strong>This needs a battery sensor, which is not set. Until then the passage stays open.</strong>`}
          </p>`;default:return d`<p class="note bad" data-hint="charging">
          <strong>The mower may hit this passage.</strong> Many mowers leave the dock by themselves after charging, and
          MowSense may notice too late to open it.
        </p>`}}fields(t){return d`<section class="card">
        <h2>Passage</h2>
        <div class="grid">
          ${U(this.draft,"name","Name",{placeholder:"Side gate"})}
          ${z(this.draft,"cover_entity_id","Cover",this.app,["cover"])}
          ${z(this.draft,"contact_entity_id","Open contact",this.app,["binary_sensor"],{optional:"None: use the state of the cover",help:"A sensor that tells whether the passage is really open."})}
          ${t.contact_entity_id?ue(this.draft,"contact_inverted","Invert the contact","Turn this on if the sensor is \u201Con\u201D while the passage is closed."):h}
          ${z(this.draft,"mower_passed_entity_id","Mower-passed sensor",this.app,["binary_sensor"],{optional:"None: close after a delay"})}
        </div>
      </section>
      <section class="card">
        <h2>Timing</h2>
        <div class="grid">
          ${_(this.draft,"open_timeout_s","Must be open within",{unit:"s",help:"Otherwise the mow is cancelled and you get an alert."})}
          ${t.mower_passed_entity_id?h:_(this.draft,"transit_close_delay_s","Close after the mower left",{unit:"s"})}
          ${_(this.draft,"docked_close_delay_s","Close after the mower docked",{unit:"s"})}
        </div>
      </section>
      <section class="card">
        <h2>While the mower charges</h2>
        ${L(this.draft,"charging","Passage",Ia)} ${this.charging(t)}
      </section>
      <section class="card">
        <h2>If the mower is unavailable</h2>
        ${ue(this.draft,"open_when_unavailable","Open when the mower is unavailable")}
        <p class="note ${t.open_when_unavailable?"caution":""}" data-hint="unavailable">
          This suits enclosed mower tunnels. Do not use it for gates at the edge of your property or gates that keep pets
          in, because they could stand open unnoticed.
        </p>
      </section>`}extra(t){let n=r=>this.run("passage/test",{passage_id:t.id,open:r},({result:s})=>`${k(s)}.`);return d`<section class="card">
      <h2>Test</h2>
      <div class="row">
        <button type="button" ?disabled=${this.working} @click=${()=>n(!0)}>Open</button>
        <button type="button" ?disabled=${this.working} @click=${()=>n(!1)}>Close</button>
      </div>
      <small>
        ${this.app.overview.switches.dry_run?"Dry run is on, so the test is only simulated.":"Moves the real passage, with its saved settings. Not possible during a mow."}
      </small>
    </section>`}deleteText(t){let n=this.config.zones.filter(r=>r.passage_ids.includes(t.id));return n.length?`It is on the route of ${n.map(r=>r.name).join(", ")}. Remove it there first.`:"MowSense will no longer open or close it."}};S("mowsense-passages",ci);var di=100;function hi(e,...i){return Object.values(e.states).filter(t=>!i.length||i.includes(t.entity_id.split(".")[0])).map(t=>{let n=t.attributes.friendly_name,r=t.entity_id;return[r,typeof n=="string"?`${n} (${r})`:r]}).sort((t,n)=>t[1].localeCompare(n[1]))}function Pa(e,i){let t=i.toLowerCase().split(/\s+/).filter(Boolean);return e.filter(([,n])=>t.every(r=>n.toLowerCase().includes(r)))}var ui=class extends I{constructor(){super(...arguments);this.value="";this.label="";this.empty=void 0;this.domains=[];this.exclude=[];this.invalid=!1;this.off=!1;this.shown=!1;this.text=null;this.active=-1}static{this.formAssociated=!0}static{this.shadowRootOptions={...I.shadowRootOptions,delegatesFocus:!0}}static{this.properties={value:{},label:{},empty:{},source:{attribute:!1},domains:{attribute:!1},exclude:{attribute:!1},invalid:{type:Boolean},off:{state:!0},shown:{state:!0},text:{state:!0},active:{state:!0}}}static{this.styles=[Y,F`
      :host {
        position: relative;
      }
      [role="listbox"] {
        position: absolute;
        top: 100%;
        right: 0;
        left: 0;
        z-index: 4;
        max-height: 280px;
        margin-top: 2px;
        overflow-y: auto;
        background: var(--card-background-color, #fff);
        border: 1px solid var(--line);
        border-radius: 6px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
      }
      [role="option"],
      .hint {
        padding: 10px 8px;
        overflow-wrap: anywhere;
      }
      [role="option"] {
        cursor: pointer;
      }
      [role="option"]:hover,
      .active {
        background: var(--secondary-background-color, #f5f5f5);
      }
      .active {
        box-shadow: inset 3px 0 0 var(--accent);
      }
      [aria-selected="true"] {
        font-weight: 500;
      }
      .hint {
        color: var(--muted);
        font-size: 0.875rem;
      }
    `]}formDisabledCallback(t){this.off=t,t&&this.close()}name(t){if(!t)return"";let n=this.source.hass.states[t];if(!n)return`${t} (not found)`;let r=n.attributes.friendly_name;return typeof r=="string"?`${r} (${t})`:t}choices(){let t=hi(this.source.hass,...this.domains).filter(([r])=>!this.exclude.includes(r)),n=Pa(t,this.text??"");return this.empty!==void 0&&!this.text?[["",this.empty],...n]:n}show(){this.shown||this.off||(this.shown=!0,this.active=-1)}close(){this.shown=!1,this.text=null,this.active=-1}pick(t){this.close(),t!==this.value&&(this.value=t,this.dispatchEvent(new Event("change",{bubbles:!0})))}press(t){let n=this.choices().slice(0,di);if(t.key==="ArrowDown"||t.key==="ArrowUp"){t.preventDefault();let r=t.key==="ArrowDown"?1:-1;this.shown?this.active=Math.min(Math.max(this.active+r,0),n.length-1):this.show()}else if(t.key==="Enter"&&this.shown){t.preventDefault();let r=n[this.active]??(this.text&&n.length===1?n[0]:void 0);r&&this.pick(r[0])}else t.key==="Escape"&&this.shown&&(t.preventDefault(),this.close())}updated(t){t.has("active")&&this.renderRoot.querySelector(".active")?.scrollIntoView({block:"nearest"})}list(){let t=this.choices(),n=t.length-di;return d`<div id="list" role="listbox" aria-label=${this.label} @mousedown=${r=>r.preventDefault()}>
      ${t.slice(0,di).map(([r,s],o)=>d`<div
            id="option-${o}"
            role="option"
            class=${o===this.active?"active":""}
            aria-selected=${r===this.value?"true":"false"}
            @click=${()=>this.pick(r)}
          >
            ${s}
          </div>`)}
      ${n>0?d`<div class="hint">${n} more. Type to search.</div>`:h}
      ${t.length?h:d`<div class="hint">No matching entity.</div>`}
    </div>`}render(){return d`<input
        type="text"
        role="combobox"
        autocomplete="off"
        autocapitalize="off"
        spellcheck="false"
        aria-label=${this.label}
        aria-autocomplete="list"
        aria-expanded=${this.shown?"true":"false"}
        aria-controls="list"
        aria-activedescendant=${this.active>=0?`option-${this.active}`:h}
        aria-invalid=${this.invalid?"true":"false"}
        placeholder=${this.empty??"Search by name or ID\u2026"}
        ?disabled=${this.off}
        .value=${this.text??this.name(this.value)}
        @focus=${t=>{this.show(),t.target.select()}}
        @click=${()=>this.show()}
        @blur=${()=>this.close()}
        @input=${t=>{this.show(),this.text=t.target.value,this.active=-1}}
        @keydown=${t=>this.press(t)}
      />${this.shown?this.list():h}`}};S("mowsense-entity-picker",ui);var pi=class extends Ne{constructor(){super(...arguments);this.command="occupancy";this.noun="rule"}items(){return this.config.occupancy_rules}blank(){return{name:"",sensor_entity_ids:[],zone_ids:null,action:"pause",go_to_action_id:null,on_clear:"auto_resume",clear_delay_min:10,max_pause_min:30}}intro(){return d`<p class="muted">
      A rule keeps the mower from starting while a sensor reports people, and interrupts a mow. A sensor that is
      unavailable counts as occupied. This is not a safety device.
    </p>`}fields(t){let n=(this.config.mowers[0]?.go_to_actions??[]).map(r=>[r.id??"",r.name]);return d`<section class="card">
        <h2>Rule</h2>
        ${U(this.draft,"name","Name",{placeholder:"People on the lawn"})}
        ${Ee(this.draft,"sensor_entity_ids","Sensors",hi(this.app.hass,"binary_sensor"),{entities:{source:this.app,domains:["binary_sensor"]},help:"The rule is active while any of them is on."})}
        ${pt(this.draft,"zone_ids",this.config.zones)}
      </section>
      <section class="card">
        <h2>During a mow</h2>
        <div class="grid">
          ${L(this.draft,"action","The mower should",[["pause","Pause"],["dock","Go to the dock"],["go_to","Go somewhere else"]],{onPick:r=>{this.draft.set("go_to_action_id",r==="go_to"?n[0]?.[0]??null:null)}})}
          ${t.action==="go_to"?L(this.draft,"go_to_action_id","Where",n,{help:n.length?void 0:"Add a go-to action on the Settings page first."}):h}
          ${L(this.draft,"on_clear","When the lawn is clear again",[["auto_resume","Resume by itself"],["notify","Ask me with a notification"]],{help:"Resuming does not check for obstacles again."})}
          ${_(this.draft,"clear_delay_min","Must be clear for",{unit:"min"})}
          ${_(this.draft,"max_pause_min","Wait at most",{unit:"min",help:"Then the mower goes home and the zone is scheduled again."})}
        </div>
      </section>`}};S("mowsense-occupancy",pi);var Ra=[0,6,12,18,24],fi=class extends O{constructor(){super(...arguments);this.draft=new M(this)}static{this.styles=[Y,F`
      .week {
        display: grid;
        grid-template-columns: 3em minmax(0, 1fr);
        gap: 6px 8px;
        align-items: center;
      }
      .track {
        position: relative;
        height: 30px;
        overflow: hidden;
        background: var(--secondary-background-color, #f5f5f5);
        border-radius: 4px;
      }
      .bar,
      .key {
        background: var(--good);
      }
      .bar {
        position: absolute;
        top: 0;
        bottom: 0;
        min-width: 3px;
      }
      .quiet {
        background: var(--disabled-text-color, #9e9e9e);
      }
      .blockout {
        background: repeating-linear-gradient(45deg, var(--bad) 0 5px, transparent 5px 9px);
      }
      .bar.quiet,
      .bar.blockout {
        top: 50%;
      }
      .hours {
        display: flex;
        justify-content: space-between;
        color: var(--muted);
        font-size: 0.75rem;
      }
      .key {
        display: inline-block;
        width: 22px;
        height: 12px;
        border-radius: 2px;
      }
      .hidden {
        position: absolute;
        width: 1px;
        height: 1px;
        overflow: hidden;
        clip-path: inset(50%);
      }
    `]}get form(){return this.draft}async save(t){let{windows:n,...r}=this.draft.changes;await this.draft.save(async()=>{n&&t&&await this.app.call("zone/save",{item_id:t.id,changes:{windows:n}}),Object.keys(r).length&&await this.app.call("config/update",{changes:r})})&&this.app.notify("Saved.")}week(t){let{windows:n,quiet_hours:r,blockouts:s}=this.draft.value,o=ar({...this.config,quiet_hours:r,blockouts:s},{...t,windows:n});return d`<section class="card">
      <h2>Week of ${t.name}</h2>
      <div class="week">
        ${me.map((a,l)=>d`<span aria-hidden="true">${a.slice(0,3)}</span>
              <div class="track">
                ${o[l].map(c=>d`<div
                      class="bar ${c.kind}"
                      title=${c.label}
                      style="left: ${c.from/1440*100}%; width: ${(c.to-c.from)/1440*100}%"
                    ></div>`)}
                <span class="hidden">${a}: ${o[l].map(c=>c.label).join(", ")||"no mowing"}</span>
              </div>`)}
        <span></span>
        <div class="hours" aria-hidden="true">${Ra.map(a=>d`<span>${a}</span>`)}</div>
      </div>
      <div class="row muted">
        <span class="key"></span> May start <span class="key quiet"></span> Quiet hours
        <span class="key blockout"></span> Blockout
      </div>
      <small>A mow also waits if it would still be running when quiet hours or a blockout begin.</small>
    </section>`}blockout(t,n){let r=`blockouts.${n}`,s=this.draft.problem(`${r}.weekdays`),o=(a,l)=>this.draft.set(`${r}.weekdays`,(l?[...t.weekdays,a]:t.weekdays.filter(c=>c!==a)).sort());return d`<div class="card" data-blockout>
      <div class="grid">
        ${U(this.draft,`${r}.name`,"Name",{placeholder:"Garden party"})}
        ${ee(this.draft,`${r}.start`,"From")} ${ee(this.draft,`${r}.end`,"To")}
      </div>
      <fieldset class="field">
        <legend>Starts on</legend>
        <div class="row">
          ${me.map((a,l)=>K(a.slice(0,3),t.weekdays.includes(l),c=>o(l,c)))}
        </div>
        ${s?d`<span class="wrong" role="alert">${s}</span>`:h}
      </fieldset>
      ${pt(this.draft,`${r}.zone_ids`,this.config.zones)}
      <div class="row">
        <button
          type="button"
          class="danger"
          @click=${()=>this.draft.set("blockouts",this.draft.value.blockouts.filter((a,l)=>l!==n))}
        >
          Remove
        </button>
      </div>
    </div>`}content(){let{zone:t,isAdmin:n}=this.app,{quiet_hours:r,blockouts:s}=this.config;this.draft.load(t?.id??"none",{windows:t?.windows??[],quiet_hours:r,blockouts:s});let o=this.draft.value;return d`
      ${this.zonePicker()} ${this.viewOnly()} ${t?this.week(t):h}
      <fieldset class="stack" ?disabled=${!n}>
        ${t?d`<section class="card">
              <h2>Mowing windows of ${t.name}</h2>
              ${gt(this.draft)}
            </section>`:h}
        <section class="card">
          <h2>Quiet hours</h2>
          ${K("Never mow during these hours, on any day",o.quiet_hours!==null,a=>this.draft.set("quiet_hours",a?{start:"18:00:00",end:"08:00:00"}:null))}
          ${o.quiet_hours?d`<div class="grid">
                ${ee(this.draft,"quiet_hours.start","From")} ${ee(this.draft,"quiet_hours.end","To")}
              </div>`:h}
        </section>
        <section class="card">
          <h2>Blockouts</h2>
          <p class="muted">Other times without mowing. One that ends before it starts ends on the next day.</p>
          ${o.blockouts.map((a,l)=>this.blockout(a,l))}
          <div class="row">
            <button
              type="button"
              @click=${()=>this.draft.set("blockouts",[...o.blockouts,{name:"",weekdays:[],start:"12:00:00",end:"14:00:00",zone_ids:null}])}
            >
              Add a blockout
            </button>
          </div>
        </section>
      </fieldset>
      ${j(this.draft,()=>this.save(t))}
    `}};S("mowsense-schedule",fi);var Ma=[["snapshots","Obstacle checks"],["log","Decision log"],["dataset","Dataset"]],mi=class extends O{constructor(){super(...arguments);this.tab="snapshots";this.filter="";this.items=null;this.more=!1;this.totalBytes=0;this.request=0}firstUpdated(t){this.load()}async load(t=!1){let n=++this.request,r=t?this.items?.at(-1)?.id:void 0,{tab:s,filter:o}=this,a={...o?{zone_id:o}:{},...r?{before:r}:{}};t||(this.items=null);let l=await(s==="dataset"?this.run("dataset/list",{...a,limit:12}):this.run("history/list",{...a,kind:s,limit:s==="log"?50:12}));n===this.request&&(this.items=[...t?this.items??[]:[],...l?.items??[]],this.more=l?.more??!1,this.totalBytes=l?.total_bytes??0,this.requestUpdate())}show(t){this.tab=t,this.load()}async confirm(t){let n=await this.run("history/feedback",{snapshot_id:t.id},({category:r})=>`Saved to the dataset: ${k(r).toLowerCase()}.`);n&&(t.feedback=n.category),this.requestUpdate()}async useAlert(t,n){let r=t.alert;if(!r)return;let s=this.zoneName(t.zone_id);if(n==="mow_anyway"&&!await this.app.ask({title:`Mow ${s} anyway?`,text:"This skips the weather, growth and obstacle checks. Only the global switches, occupancy, the mower and the passages are checked.",confirm:"Mow Anyway"}))return;await this.run("alert/action",{alert_id:r.id,action:n},({reply:a})=>k(a))&&this.load()}snapshot(t){let{units:n,hass:r,isAdmin:s}=this.app,o=t.clear===null?"Check failed":t.clear?"Clear":"Possible obstacle",a=(l,c)=>d`<button type="button" ?disabled=${this.working} @click=${c}>${l}</button>`;return d`<section class="card" data-snapshot=${t.id}>
      <h3>${this.zoneName(t.zone_id)}: ${o}</h3>
      ${pe(r,`snapshot/${t.id}`,`Obstacle check of ${n.time(t.at)}`)}
      <p>
        ${t.objects.length?`${t.objects.join(", ")}. `:""}${t.reasoning}
        ${t.confidence===null?"":`(${fe(t.confidence)})`}
      </p>
      <small>${n.time(t.at)}${t.model?`, ${t.model}`:""}</small>
      ${t.feedback?d`<small>Saved to the dataset as: ${k(t.feedback).toLowerCase()}</small>`:h}
      ${s?d`<div class="row">
            ${t.clear!==null&&!t.feedback?a(t.clear?"Correct, clear":"Correct, obstacle",()=>this.confirm(t)):h}
            ${t.alert?d`${t.feedback?h:a("Mark as Clean",()=>this.useAlert(t,"mark_clean"))}
                ${t.alert.can_start?a("Mow Anyway",()=>this.useAlert(t,"mow_anyway")):h}`:h}
          </div>`:h}
    </section>`}entry(t){let{title:n,detail:r}=sr(t);return d`<div>
      <strong>${n}</strong> ${t.simulated?d`<small>(simulated)</small>`:h}
      <div>${r}</div>
      <small>${this.app.units.time(t.at)}${t.zone_id?` \xB7 ${this.zoneName(t.zone_id)}`:""}</small>
    </div>`}datasetCard(t){let{units:n,hass:r,isAdmin:s}=this.app,o=async()=>{await this.app.ask({title:"Delete this item?",text:"Both pictures and their record are deleted.",confirm:"Delete"})&&(await this.run("dataset/delete",{item_id:t.id},"The item was deleted."),await this.load())};return d`<section class="card" data-item=${t.id}>
      <h3>${this.zoneName(t.zone_id)}: ${k(t.category).toLowerCase()}</h3>
      ${pe(r,`dataset/${t.id}`,`Dataset item of ${n.time(t.at)}`)}
      <small>${n.time(t.at)}</small>
      ${s?d`<div class="row">
            <button type="button" class="danger" ?disabled=${this.working} @click=${o}>Delete</button>
          </div>`:h}
    </section>`}list(){let{items:t,tab:n}=this;return t?t.length?n==="log"?d`<section class="card">${t.map(r=>this.entry(r))}</section>`:d`<div class="cards">
      ${n==="snapshots"?t.map(r=>this.snapshot(r)):t.map(r=>this.datasetCard(r))}
    </div>`:d`<p class="muted">Nothing here yet.</p>`:d`<p class="muted" role="status">Loading…</p>`}content(){let{retention:t,zones:n}=this.config;return d`
      <div class="row" role="tablist">
        ${Ma.map(([r,s])=>d`<button type="button" role="tab" aria-selected=${r===this.tab?"true":"false"} @click=${()=>this.show(r)}>
              ${s}
            </button>`)}
      </div>
      <div class="row">
        <div class="grow">
          <select
            aria-label="Zone"
            @change=${r=>{this.filter=r.target.value,this.load()}}
          >
            <option value="">Every zone</option>
            ${n.map(r=>d`<option value=${r.id}>${r.name}</option>`)}
          </select>
        </div>
        <button type="button" ?disabled=${this.working} @click=${()=>this.load()}>Refresh</button>
      </div>
      <small>
        ${this.tab==="dataset"?`Pictures that you judged, for training later. ${Math.round(this.totalBytes/1024**2)} of ${t.dataset_max_mb} MB used.`:`Kept for ${t.history_days} days.`}
      </small>
      ${this.list()}
      ${this.more&&this.items?d`<div class="row">
            <button type="button" ?disabled=${this.working} @click=${()=>this.load(!0)}>Show more</button>
          </div>`:h}
    `}};S("mowsense-history",mi);var Fa=[["temperature","Temperature","sensor"],["humidity","Humidity","sensor"],["wind","Wind speed","sensor"],["solar","Solar radiation","sensor"],["rainfall","Rainfall","sensor"],["rain_state","Raining","binary_sensor"]],Da=[["vision_problem","Obstacle or failed check"],["mower_passage_problem","Mower or passage problem (urgent)"],["which_zone","Which zone was mowed?"],["started_finished","Started and finished"],["delayed_skipped","Delayed or skipped"],["sensor_problem","A sensor problem blocks mowing"]],gi=class extends O{constructor(){super(...arguments);this.draft=new M(this);this.models=null;this.modelError=""}get form(){return this.draft}async save(){let{changes:t}=this.draft;await this.draft.save(()=>this.app.call("config/update",{changes:t}))&&this.app.notify("Saved.")}async findModels(){let{url:t}=this.draft.value.ollama,n=await this.run("ollama/models",t?{url:t}:{});n&&(this.models=n.models,this.modelError=n.error?`${k(n.error)}.`:n.models.length?"":"The server has no models.",this.requestUpdate())}mower(){let{mower:t}=this.draft.value;return d`<section class="card">
      <h2>Mower</h2>
      <div class="grid">
        ${z(this.draft,"mower.entity_id","Mower",this.app,["lawn_mower"])}
        ${z(this.draft,"mower.battery_entity_id","Battery sensor",this.app,["sensor"],{optional:"None",help:"With one, a scheduled mow needs 80% charge."})}
        ${_(this.draft,"mower.recharge_threshold","Recharge threshold",{unit:"%",help:"A mower that goes home with less battery than this is recharging."})}
        ${_(this.draft,"mower.start_confirm_timeout_s","Must report mowing within",{unit:"s",help:"Increase this if your mower leaves the dock slowly or waits for a position fix."})}
      </div>
      <p class="note ${t.battery_entity_id?"":"caution"}" data-hint="manual-dock">
        Telling a manual dock from a recharge needs a battery sensor. Without one, every early return to the dock counts
        as a recharge.
      </p>
      <details>
        <summary>Current zone, for mows that were started by hand</summary>
        <div class="grid">
          ${t.current_zone_template?h:z(this.draft,"mower.current_zone_entity_id","Sensor with the current zone",this.app,[],{optional:"None"})}
          ${t.current_zone_entity_id?h:U(this.draft,"mower.current_zone_template","Or a template",{optional:!0,help:"Must give the name or ID of a zone."})}
        </div>
      </details>
      <details>
        <summary>Custom dock, pause and resume actions</summary>
        <div class="stack">
          ${he(this.draft,"mower.dock_action","Dock (YAML)","Empty: lawn_mower.dock")}
          ${he(this.draft,"mower.pause_action","Pause (YAML)","Empty: lawn_mower.pause")}
          ${he(this.draft,"mower.resume_action","Resume (YAML)","Empty: lawn_mower.start_mowing")}
        </div>
      </details>
      <details>
        <summary>Go-to actions, for occupancy rules</summary>
        <div class="stack">
          ${t.go_to_actions.map((n,r)=>d`<div class="stack">
                ${U(this.draft,`mower.go_to_actions.${r}.name`,"Name",{placeholder:"Behind the shed"})}
                ${he(this.draft,`mower.go_to_actions.${r}.action`,"Actions (YAML)")}
                <div class="row">
                  <button
                    type="button"
                    class="danger"
                    @click=${()=>{this.draft.forget("mower.go_to_actions."),this.draft.set("mower.go_to_actions",t.go_to_actions.filter((s,o)=>o!==r))}}
                  >
                    Remove
                  </button>
                </div>
              </div>`)}
          <div class="row">
            <button
              type="button"
              @click=${()=>this.draft.set("mower.go_to_actions",[...t.go_to_actions,{name:"",action:[]}])}
            >
              Add a go-to action
            </button>
          </div>
        </div>
      </details>
    </section>`}weather(){let{units:t}=this.app,{weather:n}=this.draft.value;return d`<section class="card">
      <h2>Weather</h2>
      <div class="grid">
        ${L(this.draft,"weather.source","Source",[["ha_entity","Home Assistant weather entity"],["open_meteo","Open-Meteo (online service)"]])}
        ${n.source==="ha_entity"?z(this.draft,"weather.entity_id","Weather entity",this.app,["weather"],{help:"Must have an hourly forecast."}):h}
      </div>
      ${n.source==="open_meteo"?d`<p class="note" data-hint="open-meteo">
            Open-Meteo is run by a third party. MowSense sends it your home coordinates, rounded to two decimals.
          </p>`:h}
      <h3>Do not mow when</h3>
      <div class="grid">
        ${_(this.draft,"weather.wetness_limit","Wetness is at least",{unit:"of 100"})}
        ${_(this.draft,"weather.rain_probability_limit","Chance of rain is at least",{unit:"%",help:"Within 3 hours."})}
        ${_(this.draft,"weather.rain_amount_limit_mm","Expected rain is at least",{quantity:{kind:"length",units:t},help:"Within 3 hours."})}
        ${_(this.draft,"weather.frost_limit_c","Temperature is at most",{quantity:{kind:"temperature",units:t},help:"Now or in the past 3 hours."})}
      </div>
      <details>
        <summary>Local sensors</summary>
        <div class="grid">
          ${Fa.map(([r,s,o])=>z(this.draft,`weather.overrides.${r}`,s,this.app,[o],{optional:"Use the weather source"}))}
          ${n.overrides.rainfall?L(this.draft,"weather.overrides.rainfall_kind","Rainfall sensor shows",[["last_24h","Rain in the last 24 hours"],["growing_total","A total that keeps growing"]],{help:"Not used if the sensor shows a rate, such as mm/h."}):h}
        </div>
      </details>
    </section>`}ollama(){let{model:t}=this.draft.value.ollama,n=(this.models??[]).filter(r=>r.vision!==!1).map(r=>[r.name,r.vision?r.name:`${r.name} (may not support pictures)`]);return d`<section class="card" id="ollama">
      <h2>Ollama</h2>
      <p class="muted">The local server that looks for obstacles. Choose a model that can read pictures.</p>
      <div class="grid">
        ${U(this.draft,"ollama.url","Address",{type:"url",optional:!0,placeholder:"http://192.168.1.10:11434",help:"For example http://192.168.1.10:11434. Ollama uses port 11434 unless you changed it."})}
        ${this.models?L(this.draft,"ollama.model","Model",n,{optional:"None"}):d`<div class="field"><label>Model</label><span>${t??"None"}</span></div>`}
      </div>
      ${this.app.isAdmin?d`<div class="row">
            <button type="button" ?disabled=${this.working} @click=${()=>this.findModels()}>Find models</button>
            ${this.modelError?d`<span class="wrong" role="alert">${this.modelError}</span>`:h}
          </div>`:h}
    </section>`}notifications(){let t=Object.keys(this.app.hass.services.notify??{}).filter(n=>n.startsWith("mobile_app_")).map(n=>[`notify.${n}`,n.slice(11).replaceAll("_"," ")]);return d`<section class="card">
      <h2>Notifications</h2>
      <div class="cards">
        ${Da.map(([n,r])=>d`<fieldset class="stack">
              <legend>${r}</legend>
              ${ue(this.draft,`notifications.${n}.persistent`,"In Home Assistant")}
              ${Ee(this.draft,`notifications.${n}.mobile_services`,"On phones",t,{empty:"No other phones"})}
            </fieldset>`)}
      </div>
    </section>`}content(){let{weather:t,ollama:n,notifications:r,retention:s,mowers:o}=this.config,{id:a,...l}=o[0];return this.draft.load("settings",{mower:l,weather:t,ollama:n,notifications:r,retention:s}),d`
      ${this.viewOnly()}
      <fieldset class="stack" ?disabled=${!this.app.isAdmin}>
        ${this.mower()} ${this.weather()} ${this.ollama()} ${this.notifications()}
        <section class="card">
          <h2>Storage</h2>
          <div class="grid">
            ${_(this.draft,"retention.history_days","Keep history for",{unit:"days"})}
            ${_(this.draft,"retention.dataset_max_mb","Dataset size limit",{unit:"MB",help:"The oldest items are deleted first. Clean references are never deleted by themselves."})}
          </div>
        </section>
      </fieldset>
      ${j(this.draft,()=>this.save())}
    `}};S("mowsense-settings",gi);var Ua=7e3;function Ba(e,i){switch(e){case"overview":return d`<mowsense-overview .app=${i}></mowsense-overview>`;case"zones":return d`<mowsense-zones .app=${i}></mowsense-zones>`;case"camera":return d`<mowsense-camera .app=${i}></mowsense-camera>`;case"passages":return d`<mowsense-passages .app=${i}></mowsense-passages>`;case"occupancy":return d`<mowsense-occupancy .app=${i}></mowsense-occupancy>`;case"schedule":return d`<mowsense-schedule .app=${i}></mowsense-schedule>`;case"history":return d`<mowsense-history .app=${i}></mowsense-history>`;case"settings":return d`<mowsense-settings .app=${i}></mowsense-settings>`}}var vi=class extends I{constructor(){super(...arguments);this.narrow=!1;this.running=!0;this.current="overview";this.zoneId="";this.section="";this.notice=null;this.question=null;this.problem="";this.noticeTimer=0;this.subscription=null;this.look=""}static{this.properties={hass:{attribute:!1,hasChanged:()=>!1},narrow:{type:Boolean},route:{attribute:!1},data:{state:!0},overview:{state:!0},current:{state:!0},zoneId:{state:!0},section:{state:!0},notice:{state:!0},question:{state:!0},problem:{state:!0}}}static{this.styles=[Y,F`
      :host {
        min-height: 100vh;
        background: var(--primary-background-color, #fafafa);
        color-scheme: light;
      }
      :host([dark]) {
        color-scheme: dark;
      }
      header {
        position: sticky;
        top: 0;
        z-index: 3;
        color: var(--app-header-text-color, #fff);
        background: var(--app-header-background-color, var(--primary-color, #03a9f4));
      }
      .bar {
        display: flex;
        align-items: center;
        gap: 8px;
        height: var(--header-height, 56px);
        padding: 0 12px;
      }
      h1 {
        margin: 0;
        font-size: 1.25rem;
        font-weight: 400;
      }
      .menu {
        min-width: 44px;
        padding: 8px;
        font-size: 1.3rem;
        line-height: 1;
        border: 0;
      }
      header button:hover:not(:disabled) {
        background: rgba(127, 127, 127, 0.25);
      }
      header :focus-visible {
        outline-color: currentColor;
        outline-offset: -3px;
      }
      nav {
        display: flex;
        overflow-x: auto;
        padding: 0 8px;
      }
      nav button {
        flex: none;
        min-height: 44px;
        border: 0;
        border-bottom: 3px solid transparent;
        border-radius: 0;
      }
      nav button[aria-current="page"] {
        border-bottom-color: currentColor;
        font-weight: 500;
      }
      main {
        max-width: 1100px;
        margin: 0 auto;
        padding: 16px;
      }
      .toast {
        position: fixed;
        right: 16px;
        bottom: 88px;
        left: 16px;
        z-index: 5;
        display: flex;
        gap: 12px;
        align-items: center;
        max-width: 520px;
        margin: 0 auto;
        padding: 8px 8px 8px 16px;
        background: var(--card-background-color, #fff);
        border: 1px solid var(--good);
        border-radius: 12px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
      }
      .toast.bad {
        border-color: var(--bad);
      }
      .toast span {
        flex: 1;
        min-width: 0;
        overflow-wrap: anywhere;
      }
      dialog {
        width: min(440px, calc(100vw - 32px));
        padding: 20px;
        color: var(--primary-text-color, #212121);
        background: var(--card-background-color, #fff);
        border: 1px solid var(--line);
        border-radius: 12px;
      }
      dialog::backdrop {
        background: rgba(0, 0, 0, 0.5);
      }
      dialog .row {
        justify-content: flex-end;
      }
    `]}get hass(){return this.connected}set hass(t){let n=!this.connected;this.connected=t;let r=JSON.stringify([t.themes?.darkMode,t.locale,t.config.unit_system,t.config.time_zone,t.user?.is_admin]);r!==this.look&&(this.look=r,this.toggleAttribute("dark",!!t.themes?.darkMode),this.requestUpdate()),n&&this.isConnected&&this.connect()}connectedCallback(){super.connectedCallback(),this.connected&&this.connect()}disconnectedCallback(){super.disconnectedCallback();let t=this.subscription;this.subscription=null,t?.then(n=>n()).catch(()=>{})}connect(){this.subscription||(this.refresh(),this.subscription=this.connected.connection.subscribeMessage(t=>{t.config_changed&&this.refresh(),t.overview!==void 0&&(this.running=t.overview!==null,t.overview&&(this.overview=t.overview),this.requestUpdate())},{type:"mowsense/subscribe"}),this.subscription.catch(t=>this.problem=xe(t).message))}async refresh(){try{this.data=await this.call("config/get"),this.problem=""}catch(t){this.problem=xe(t).message}}call(t,n={}){return this.connected.callWS({type:`mowsense/${t}`,...n})}notify(t,n=!1){window.clearTimeout(this.noticeTimer),this.notice={text:t,bad:n},this.noticeTimer=window.setTimeout(()=>this.notice=null,Ua)}ask(t){return this.question?.answer(!1),new Promise(n=>this.question={...t,answer:n})}answer(t){this.question?.answer(t),this.question=null}async mayLeave(){let t=this.renderRoot.querySelector("main > *");if(!t?.form?.dirty)return!0;let n=await this.ask({title:"Discard changes?",text:"This page has changes that are not saved.",confirm:"Discard"});return n&&t.form.discard(),n}async open(t,n=""){if(t!==this.current&&!await this.mayLeave()||(this.section=n,t===this.current))return;this.current=t;let r=`${this.route?.prefix??"/mowsense"}/${t}`;window.history.pushState(null,"",r),window.dispatchEvent(new CustomEvent("location-changed",{detail:{replace:!1}})),window.scrollTo(0,0)}async selectZone(t){return t!==this.zoneId&&!await this.mayLeave()?!1:(this.zoneId=t,!0)}willUpdate(t){if(t.has("route")){let n=this.route?.path.split("/")[1]||"overview";this.current=ii.find(([r])=>r===n)?.[0]??"overview"}}updated(t){let n=this.renderRoot.querySelector("dialog");this.question&&n&&!n.open&&n.showModal(),t.has("current")&&this.renderRoot.querySelector('nav [aria-current="page"]')?.scrollIntoView({block:"nearest",inline:"nearest"})}body(){let{connected:t,data:n,overview:r}=this;if(this.problem&&!n)return d`<p class="note bad" role="alert">${this.problem}</p>`;if(!t||!n||!r)return d`<p class="muted" role="status">Loading…</p>`;let s=n.config.zones,o=this,a=this.current==="zones"&&this.zoneId&&!s.some(c=>c.id===this.zoneId),l={get hass(){return o.connected??t},section:a?"":this.section,arrived:()=>this.section="",units:new ut(t),data:n,overview:r,isAdmin:t.user?.is_admin??!1,zone:s.find(c=>c.id===this.zoneId)??s[0],call:(c,u)=>this.call(c,u),notify:(c,u)=>this.notify(c,u),ask:c=>this.ask(c),open:(c,u)=>{this.open(c,u)},selectZone:c=>this.selectZone(c)};return Ba(this.current,l)}render(){let{question:t,notice:n}=this;return d`
      <header>
        <div class="bar">
          ${this.narrow?d`<button
                type="button"
                class="menu"
                aria-label="Open the sidebar"
                @click=${()=>this.dispatchEvent(new CustomEvent("hass-toggle-menu",{bubbles:!0,composed:!0}))}
              >
                ☰
              </button>`:h}
          <h1>MowSense</h1>
        </div>
        <nav aria-label="Pages">
          ${ii.map(([r,s])=>d`<button
                type="button"
                aria-current=${r===this.current?"page":"false"}
                @click=${()=>this.open(r)}
              >
                ${s}
              </button>`)}
        </nav>
      </header>
      ${this.running?h:d`<p class="note bad" role="alert">MowSense is not running. What you see may be old.</p>`}
      <main>${this.body()}</main>
      ${n?d`<div class="toast ${n.bad?"bad":""}" role=${n.bad?"alert":"status"}>
            <span>${n.text}</span>
            <button type="button" aria-label="Close" @click=${()=>this.notice=null}>✕</button>
          </div>`:h}
      ${t?d`<dialog aria-labelledby="question" @cancel=${()=>this.answer(!1)}>
            <div class="stack">
              <h2 id="question">${t.title}</h2>
              <p>${t.text}</p>
              <div class="row">
                <button type="button" @click=${()=>this.answer(!1)}>Cancel</button>
                <button type="button" class="primary" @click=${()=>this.answer(!0)}>
                  ${t.confirm}
                </button>
              </div>
            </div>
          </dialog>`:h}
    `}};S("mowsense-panel",vi);export{vi as MowSensePanel};
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
lit-html/lit-html.js:
lit-element/lit-element.js:
lit-html/directive.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

js-yaml/dist/js-yaml.mjs:
  (*! js-yaml 5.6.2 https://github.com/nodeca/js-yaml @license MIT *)

lit-html/directive-helpers.js:
lit-html/directives/live.js:
  (**
   * @license
   * Copyright 2020 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
