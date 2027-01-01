var Ke=globalThis,Ye=Ke.ShadowRoot&&(Ke.ShadyCSS===void 0||Ke.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,vt=Symbol(),fn=new WeakMap,Ne=class{constructor(n,t,i){if(this._$cssResult$=!0,i!==vt)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=n,this.t=t}get styleSheet(){let n=this.o,t=this.t;if(Ye&&n===void 0){let i=t!==void 0&&t.length===1;i&&(n=fn.get(t)),n===void 0&&((this.o=n=new CSSStyleSheet).replaceSync(this.cssText),i&&fn.set(t,n))}return n}toString(){return this.cssText}},mn=e=>new Ne(typeof e=="string"?e:e+"",void 0,vt),q=(e,...n)=>{let t=e.length===1?e[0]:n.reduce((i,r,s)=>i+(o=>{if(o._$cssResult$===!0)return o.cssText;if(typeof o=="number")return o;throw Error("Value passed to 'css' function must be a 'css' function result: "+o+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(r)+e[s+1],e[0]);return new Ne(t,e,vt)},gn=(e,n)=>{if(Ye)e.adoptedStyleSheets=n.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(let t of n){let i=document.createElement("style"),r=Ke.litNonce;r!==void 0&&i.setAttribute("nonce",r),i.textContent=t.cssText,e.appendChild(i)}},yt=Ye?e=>e:e=>e instanceof CSSStyleSheet?(n=>{let t="";for(let i of n.cssRules)t+=i.cssText;return mn(t)})(e):e;var{is:or,defineProperty:ar,getOwnPropertyDescriptor:lr,getOwnPropertyNames:cr,getOwnPropertySymbols:dr,getPrototypeOf:ur}=Object,We=globalThis,vn=We.trustedTypes,hr=vn?vn.emptyScript:"",pr=We.reactiveElementPolyfillSupport,Oe=(e,n)=>e,wt={toAttribute(e,n){switch(n){case Boolean:e=e?hr:null;break;case Object:case Array:e=e==null?e:JSON.stringify(e)}return e},fromAttribute(e,n){let t=e;switch(n){case Boolean:t=e!==null;break;case Number:t=e===null?null:Number(e);break;case Object:case Array:try{t=JSON.parse(e)}catch{t=null}}return t}},wn=(e,n)=>!or(e,n),yn={attribute:!0,type:String,converter:wt,reflect:!1,useDefault:!1,hasChanged:wn};Symbol.metadata??=Symbol("metadata"),We.litPropertyMetadata??=new WeakMap;var j=class extends HTMLElement{static addInitializer(n){this._$Ei(),(this.l??=[]).push(n)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(n,t=yn){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(n)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(n,t),!t.noAccessor){let i=Symbol(),r=this.getPropertyDescriptor(n,i,t);r!==void 0&&ar(this.prototype,n,r)}}static getPropertyDescriptor(n,t,i){let{get:r,set:s}=lr(this.prototype,n)??{get(){return this[t]},set(o){this[t]=o}};return{get:r,set(o){let a=r?.call(this);s?.call(this,o),this.requestUpdate(n,a,i)},configurable:!0,enumerable:!0}}static getPropertyOptions(n){return this.elementProperties.get(n)??yn}static _$Ei(){if(this.hasOwnProperty(Oe("elementProperties")))return;let n=ur(this);n.finalize(),n.l!==void 0&&(this.l=[...n.l]),this.elementProperties=new Map(n.elementProperties)}static finalize(){if(this.hasOwnProperty(Oe("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(Oe("properties"))){let t=this.properties,i=[...cr(t),...dr(t)];for(let r of i)this.createProperty(r,t[r])}let n=this[Symbol.metadata];if(n!==null){let t=litPropertyMetadata.get(n);if(t!==void 0)for(let[i,r]of t)this.elementProperties.set(i,r)}this._$Eh=new Map;for(let[t,i]of this.elementProperties){let r=this._$Eu(t,i);r!==void 0&&this._$Eh.set(r,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(n){let t=[];if(Array.isArray(n)){let i=new Set(n.flat(1/0).reverse());for(let r of i)t.unshift(yt(r))}else n!==void 0&&t.push(yt(n));return t}static _$Eu(n,t){let i=t.attribute;return i===!1?void 0:typeof i=="string"?i:typeof n=="string"?n.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(n=>this.enableUpdating=n),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(n=>n(this))}addController(n){(this._$EO??=new Set).add(n),this.renderRoot!==void 0&&this.isConnected&&n.hostConnected?.()}removeController(n){this._$EO?.delete(n)}_$E_(){let n=new Map,t=this.constructor.elementProperties;for(let i of t.keys())this.hasOwnProperty(i)&&(n.set(i,this[i]),delete this[i]);n.size>0&&(this._$Ep=n)}createRenderRoot(){let n=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return gn(n,this.constructor.elementStyles),n}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(n=>n.hostConnected?.())}enableUpdating(n){}disconnectedCallback(){this._$EO?.forEach(n=>n.hostDisconnected?.())}attributeChangedCallback(n,t,i){this._$AK(n,i)}_$ET(n,t){let i=this.constructor.elementProperties.get(n),r=this.constructor._$Eu(n,i);if(r!==void 0&&i.reflect===!0){let s=(i.converter?.toAttribute!==void 0?i.converter:wt).toAttribute(t,i.type);this._$Em=n,s==null?this.removeAttribute(r):this.setAttribute(r,s),this._$Em=null}}_$AK(n,t){let i=this.constructor,r=i._$Eh.get(n);if(r!==void 0&&this._$Em!==r){let s=i.getPropertyOptions(r),o=typeof s.converter=="function"?{fromAttribute:s.converter}:s.converter?.fromAttribute!==void 0?s.converter:wt;this._$Em=r;let a=o.fromAttribute(t,s.type);this[r]=a??this._$Ej?.get(r)??a,this._$Em=null}}requestUpdate(n,t,i,r=!1,s){if(n!==void 0){let o=this.constructor;if(r===!1&&(s=this[n]),i??=o.getPropertyOptions(n),!((i.hasChanged??wn)(s,t)||i.useDefault&&i.reflect&&s===this._$Ej?.get(n)&&!this.hasAttribute(o._$Eu(n,i))))return;this.C(n,t,i)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(n,t,{useDefault:i,reflect:r,wrapped:s},o){i&&!(this._$Ej??=new Map).has(n)&&(this._$Ej.set(n,o??t??this[n]),s!==!0||o!==void 0)||(this._$AL.has(n)||(this.hasUpdated||i||(t=void 0),this._$AL.set(n,t)),r===!0&&this._$Em!==n&&(this._$Eq??=new Set).add(n))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}let n=this.scheduleUpdate();return n!=null&&await n,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[r,s]of this._$Ep)this[r]=s;this._$Ep=void 0}let i=this.constructor.elementProperties;if(i.size>0)for(let[r,s]of i){let{wrapped:o}=s,a=this[r];o!==!0||this._$AL.has(r)||a===void 0||this.C(r,void 0,s,a)}}let n=!1,t=this._$AL;try{n=this.shouldUpdate(t),n?(this.willUpdate(t),this._$EO?.forEach(i=>i.hostUpdate?.()),this.update(t)):this._$EM()}catch(i){throw n=!1,this._$EM(),i}n&&this._$AE(t)}willUpdate(n){}_$AE(n){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(n)),this.updated(n)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(n){return!0}update(n){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(n){}firstUpdated(n){}};j.elementStyles=[],j.shadowRootOptions={mode:"open"},j[Oe("elementProperties")]=new Map,j[Oe("finalized")]=new Map,pr?.({ReactiveElement:j}),(We.reactiveElementVersions??=[]).push("2.1.2");var bt=globalThis,_n=e=>e,je=bt.trustedTypes,bn=je?je.createPolicy("lit-html",{createHTML:e=>e}):void 0,$t="$lit$",G=`lit$${Math.random().toFixed(9).slice(2)}$`,kt="?"+G,fr=`<${kt}>`,ie=document,Ie=()=>ie.createComment(""),Pe=e=>e===null||typeof e!="object"&&typeof e!="function",At=Array.isArray,En=e=>At(e)||typeof e?.[Symbol.iterator]=="function",_t=`[ 	
\f\r]`,Le=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,$n=/-->/g,kn=/>/g,te=RegExp(`>|${_t}(?:([^\\s"'>=/]+)(${_t}*=${_t}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),An=/'/g,Sn=/"/g,xn=/^(?:script|style|textarea|title)$/i,St=e=>(n,...t)=>({_$litType$:e,strings:n,values:t}),d=St(1),Cn=St(2),Ma=St(3),D=Symbol.for("lit-noChange"),h=Symbol.for("lit-nothing"),Tn=new WeakMap,ne=ie.createTreeWalker(ie,129);function Nn(e,n){if(!At(e)||!e.hasOwnProperty("raw"))throw Error("invalid template strings array");return bn!==void 0?bn.createHTML(n):n}var On=(e,n)=>{let t=e.length-1,i=[],r,s=n===2?"<svg>":n===3?"<math>":"",o=Le;for(let a=0;a<t;a++){let l=e[a],c,u,p=-1,f=0;for(;f<l.length&&(o.lastIndex=f,u=o.exec(l),u!==null);)f=o.lastIndex,o===Le?u[1]==="!--"?o=$n:u[1]!==void 0?o=kn:u[2]!==void 0?(xn.test(u[2])&&(r=RegExp("</"+u[2],"g")),o=te):u[3]!==void 0&&(o=te):o===te?u[0]===">"?(o=r??Le,p=-1):u[1]===void 0?p=-2:(p=o.lastIndex-u[2].length,c=u[1],o=u[3]===void 0?te:u[3]==='"'?Sn:An):o===Sn||o===An?o=te:o===$n||o===kn?o=Le:(o=te,r=void 0);let v=o===te&&e[a+1].startsWith("/>")?" ":"";s+=o===Le?l+fr:p>=0?(i.push(c),l.slice(0,p)+$t+l.slice(p)+G+v):l+G+(p===-2?a:v)}return[Nn(e,s+(e[t]||"<?>")+(n===2?"</svg>":n===3?"</math>":"")),i]},Re=class e{constructor({strings:n,_$litType$:t},i){let r;this.parts=[];let s=0,o=0,a=n.length-1,l=this.parts,[c,u]=On(n,t);if(this.el=e.createElement(c,i),ne.currentNode=this.el.content,t===2||t===3){let p=this.el.content.firstChild;p.replaceWith(...p.childNodes)}for(;(r=ne.nextNode())!==null&&l.length<a;){if(r.nodeType===1){if(r.hasAttributes())for(let p of r.getAttributeNames())if(p.endsWith($t)){let f=u[o++],v=r.getAttribute(p).split(G),y=/([.?@])?(.*)/.exec(f);l.push({type:1,index:s,name:y[2],strings:v,ctor:y[1]==="."?Ve:y[1]==="?"?Ze:y[1]==="@"?Qe:se}),r.removeAttribute(p)}else p.startsWith(G)&&(l.push({type:6,index:s}),r.removeAttribute(p));if(xn.test(r.tagName)){let p=r.textContent.split(G),f=p.length-1;if(f>0){r.textContent=je?je.emptyScript:"";for(let v=0;v<f;v++)r.append(p[v],Ie()),ne.nextNode(),l.push({type:2,index:++s});r.append(p[f],Ie())}}}else if(r.nodeType===8)if(r.data===kt)l.push({type:2,index:s});else{let p=-1;for(;(p=r.data.indexOf(G,p+1))!==-1;)l.push({type:7,index:s}),p+=G.length-1}s++}}static createElement(n,t){let i=ie.createElement("template");return i.innerHTML=n,i}};function re(e,n,t=e,i){if(n===D)return n;let r=i!==void 0?t._$Co?.[i]:t._$Cl,s=Pe(n)?void 0:n._$litDirective$;return r?.constructor!==s&&(r?._$AO?.(!1),s===void 0?r=void 0:(r=new s(e),r._$AT(e,t,i)),i!==void 0?(t._$Co??=[])[i]=r:t._$Cl=r),r!==void 0&&(n=re(e,r._$AS(e,n.values),r,i)),n}var Ge=class{constructor(n,t){this._$AV=[],this._$AN=void 0,this._$AD=n,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(n){let{el:{content:t},parts:i}=this._$AD,r=(n?.creationScope??ie).importNode(t,!0);ne.currentNode=r;let s=ne.nextNode(),o=0,a=0,l=i[0];for(;l!==void 0;){if(o===l.index){let c;l.type===2?c=new me(s,s.nextSibling,this,n):l.type===1?c=new l.ctor(s,l.name,l.strings,this,n):l.type===6&&(c=new Je(s,this,n)),this._$AV.push(c),l=i[++a]}o!==l?.index&&(s=ne.nextNode(),o++)}return ne.currentNode=ie,r}p(n){let t=0;for(let i of this._$AV)i!==void 0&&(i.strings!==void 0?(i._$AI(n,i,t),t+=i.strings.length-2):i._$AI(n[t])),t++}},me=class e{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(n,t,i,r){this.type=2,this._$AH=h,this._$AN=void 0,this._$AA=n,this._$AB=t,this._$AM=i,this.options=r,this._$Cv=r?.isConnected??!0}get parentNode(){let n=this._$AA.parentNode,t=this._$AM;return t!==void 0&&n?.nodeType===11&&(n=t.parentNode),n}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(n,t=this){n=re(this,n,t),Pe(n)?n===h||n==null||n===""?(this._$AH!==h&&this._$AR(),this._$AH=h):n!==this._$AH&&n!==D&&this._(n):n._$litType$!==void 0?this.$(n):n.nodeType!==void 0?this.T(n):En(n)?this.k(n):this._(n)}O(n){return this._$AA.parentNode.insertBefore(n,this._$AB)}T(n){this._$AH!==n&&(this._$AR(),this._$AH=this.O(n))}_(n){this._$AH!==h&&Pe(this._$AH)?this._$AA.nextSibling.data=n:this.T(ie.createTextNode(n)),this._$AH=n}$(n){let{values:t,_$litType$:i}=n,r=typeof i=="number"?this._$AC(n):(i.el===void 0&&(i.el=Re.createElement(Nn(i.h,i.h[0]),this.options)),i);if(this._$AH?._$AD===r)this._$AH.p(t);else{let s=new Ge(r,this),o=s.u(this.options);s.p(t),this.T(o),this._$AH=s}}_$AC(n){let t=Tn.get(n.strings);return t===void 0&&Tn.set(n.strings,t=new Re(n)),t}k(n){At(this._$AH)||(this._$AH=[],this._$AR());let t=this._$AH,i,r=0;for(let s of n)r===t.length?t.push(i=new e(this.O(Ie()),this.O(Ie()),this,this.options)):i=t[r],i._$AI(s),r++;r<t.length&&(this._$AR(i&&i._$AB.nextSibling,r),t.length=r)}_$AR(n=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);n!==this._$AB;){let i=_n(n).nextSibling;_n(n).remove(),n=i}}setConnected(n){this._$AM===void 0&&(this._$Cv=n,this._$AP?.(n))}},se=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(n,t,i,r,s){this.type=1,this._$AH=h,this._$AN=void 0,this.element=n,this.name=t,this._$AM=r,this.options=s,i.length>2||i[0]!==""||i[1]!==""?(this._$AH=Array(i.length-1).fill(new String),this.strings=i):this._$AH=h}_$AI(n,t=this,i,r){let s=this.strings,o=!1;if(s===void 0)n=re(this,n,t,0),o=!Pe(n)||n!==this._$AH&&n!==D,o&&(this._$AH=n);else{let a=n,l,c;for(n=s[0],l=0;l<s.length-1;l++)c=re(this,a[i+l],t,l),c===D&&(c=this._$AH[l]),o||=!Pe(c)||c!==this._$AH[l],c===h?n=h:n!==h&&(n+=(c??"")+s[l+1]),this._$AH[l]=c}o&&!r&&this.j(n)}j(n){n===h?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,n??"")}},Ve=class extends se{constructor(){super(...arguments),this.type=3}j(n){this.element[this.name]=n===h?void 0:n}},Ze=class extends se{constructor(){super(...arguments),this.type=4}j(n){this.element.toggleAttribute(this.name,!!n&&n!==h)}},Qe=class extends se{constructor(n,t,i,r,s){super(n,t,i,r,s),this.type=5}_$AI(n,t=this){if((n=re(this,n,t,0)??h)===D)return;let i=this._$AH,r=n===h&&i!==h||n.capture!==i.capture||n.once!==i.once||n.passive!==i.passive,s=n!==h&&(i===h||r);r&&this.element.removeEventListener(this.name,this,i),s&&this.element.addEventListener(this.name,this,n),this._$AH=n}handleEvent(n){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,n):this._$AH.handleEvent(n)}},Je=class{constructor(n,t,i){this.element=n,this.type=6,this._$AN=void 0,this._$AM=t,this.options=i}get _$AU(){return this._$AM._$AU}_$AI(n){re(this,n)}},Ln={M:$t,P:G,A:kt,C:1,L:On,R:Ge,D:En,V:re,I:me,H:se,N:Ze,U:Qe,B:Ve,F:Je},mr=bt.litHtmlPolyfillSupport;mr?.(Re,me),(bt.litHtmlVersions??=[]).push("3.3.3");var In=(e,n,t)=>{let i=t?.renderBefore??n,r=i._$litPart$;if(r===void 0){let s=t?.renderBefore??null;i._$litPart$=r=new me(n.insertBefore(Ie(),s),s,void 0,t??{})}return r._$AI(e),r};var Tt=globalThis,U=class extends j{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let n=super.createRenderRoot();return this.renderOptions.renderBefore??=n.firstChild,n}update(n){let t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(n),this._$Do=In(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return D}};U._$litElement$=!0,U.finalized=!0,Tt.litElementHydrateSupport?.({LitElement:U});var gr=Tt.litElementPolyfillSupport;gr?.({LitElement:U});(Tt.litElementVersions??=[]).push("4.2.2");var $=Symbol("NOT_RESOLVED");function O(e,n){return{tagName:e,nodeKind:"scalar",implicit:n.implicit??!1,matchByTagPrefix:n.matchByTagPrefix??!1,implicitFirstChars:n.implicitFirstChars??null,resolve:n.resolve,checkPattern:n.checkPattern??(t=>n.resolve(t,!1,e)!==$),identify:n.identify,represent:n.represent??(t=>String(t)),representTagName:n.representTagName??(()=>e)}}function Kt(e,n){let t=n.finalize===void 0;return{tagName:e,nodeKind:"sequence",implicit:!1,matchByTagPrefix:n.matchByTagPrefix??!1,create:n.create,addItem:n.addItem,finalize:n.finalize??(i=>i),carrierIsResult:t,identify:n.identify,represent:n.represent??(i=>i),representTagName:n.representTagName??(()=>e)}}function rt(e,n){let t=n.finalize===void 0;return{tagName:e,nodeKind:"mapping",implicit:!1,matchByTagPrefix:n.matchByTagPrefix??!1,create:n.create,addPair:n.addPair,has:n.has,keys:n.keys,get:n.get,finalize:n.finalize??(i=>i),carrierIsResult:t,identify:n.identify,represent:n.represent??(i=>i),representTagName:n.representTagName??(()=>e)}}var vr=O("tag:yaml.org,2002:str",{resolve:e=>e,identify:e=>typeof e=="string"}),yr=["","~","null","Null","NULL"],wr=O("tag:yaml.org,2002:null",{implicit:!0,implicitFirstChars:["","~","n","N"],resolve:e=>yr.indexOf(e)!==-1?null:$,identify:e=>e===null,represent:()=>"null"}),_r=O("tag:yaml.org,2002:null",{implicit:!0,implicitFirstChars:["n"],resolve:(e,n)=>e==="null"||n&&e===""?null:$,identify:e=>e===null,represent:()=>"null"}),br=["","~","null","Null","NULL"],$r=O("tag:yaml.org,2002:null",{implicit:!0,implicitFirstChars:["","~","n","N"],resolve:e=>br.indexOf(e)!==-1?null:$,identify:e=>e===null,represent:()=>"null"}),kr=["true","True","TRUE"],Ar=["false","False","FALSE"],Sr=O("tag:yaml.org,2002:bool",{implicit:!0,implicitFirstChars:["t","T","f","F"],resolve:e=>kr.indexOf(e)!==-1?!0:Ar.indexOf(e)!==-1?!1:$,identify:e=>Object.prototype.toString.call(e)==="[object Boolean]",represent:e=>e?"true":"false"}),Tr=["true"],Er=["false"],xr=O("tag:yaml.org,2002:bool",{implicit:!0,implicitFirstChars:["t","f"],resolve:e=>Tr.indexOf(e)!==-1?!0:Er.indexOf(e)!==-1?!1:$,identify:e=>Object.prototype.toString.call(e)==="[object Boolean]",represent:e=>e?"true":"false"}),Cr=["true","True","TRUE","y","Y","yes","Yes","YES","on","On","ON"],Nr=["false","False","FALSE","n","N","no","No","NO","off","Off","OFF"],Or=O("tag:yaml.org,2002:bool",{implicit:!0,implicitFirstChars:["y","Y","n","N","t","T","f","F","o","O"],resolve:e=>Cr.indexOf(e)!==-1?!0:Nr.indexOf(e)!==-1?!1:$,identify:e=>Object.prototype.toString.call(e)==="[object Boolean]",represent:e=>e?"true":"false"}),Lr=new RegExp("^(?:0o[0-7]+|0x[0-9a-fA-F]+|[-+]?[0-9]+)$"),Ir=new RegExp("^(?:[-+]?0b[0-1]+|[-+]?0o[0-7]+|[-+]?0x[0-9a-fA-F]+|[-+]?[0-9]+)$");function Pr(e){let n=e,t=1;return(n[0]==="-"||n[0]==="+")&&(n[0]==="-"&&(t=-1),n=n.slice(1)),n.startsWith("0b")?t*parseInt(n.slice(2),2):n.startsWith("0o")?t*parseInt(n.slice(2),8):n.startsWith("0x")?t*parseInt(n.slice(2),16):t*parseInt(n,10)}function Qn(e){return Lr.test(e)}function Rr(e,n){if(n){if(!Ir.test(e))return $}else if(!Qn(e))return $;let t=Pr(e);return Number.isFinite(t)?t:$}var Jn=O("tag:yaml.org,2002:int",{implicit:!0,implicitFirstChars:["-","+",..."0123456789"],resolve:Rr,checkPattern:Qn,identify:e=>Number.isInteger(e)&&!Object.is(e,-0)&&e.toString(10).indexOf("e")<0,represent:e=>e.toString(10)}),Fr=new RegExp("^-?(?:0|[1-9][0-9]*)$"),Mr=new RegExp("^(?:[-+]?0b[0-1]+|[-+]?0o[0-7]+|[-+]?0x[0-9a-fA-F]+|[-+]?[0-9]+)$");function Dr(e){let n=e,t=1;return(n[0]==="-"||n[0]==="+")&&(n[0]==="-"&&(t=-1),n=n.slice(1)),n.startsWith("0b")?t*parseInt(n.slice(2),2):n.startsWith("0o")?t*parseInt(n.slice(2),8):n.startsWith("0x")?t*parseInt(n.slice(2),16):t*parseInt(n,10)}function Xn(e){return Fr.test(e)}function Ur(e,n){if(n){if(!Mr.test(e))return $}else if(!Xn(e))return $;let t=Dr(e);return Number.isFinite(t)?t:$}var Br=O("tag:yaml.org,2002:int",{implicit:!0,implicitFirstChars:["-",..."0123456789"],resolve:Ur,checkPattern:Xn,identify:e=>Number.isInteger(e)&&!Object.is(e,-0)&&e.toString(10).indexOf("e")<0,represent:e=>e.toString(10)}),zr=new RegExp("^(?:[-+]?0b[0-1_]+|[-+]?0[0-7_]+|[-+]?0x[0-9a-fA-F_]+|[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+|[-+]?(?:0|[1-9][0-9_]*))$");function qr(e){let n=e.replace(/_/g,""),t=1;if((n[0]==="-"||n[0]==="+")&&(n[0]==="-"&&(t=-1),n=n.slice(1)),n.startsWith("0b"))return t*parseInt(n.slice(2),2);if(n.startsWith("0x"))return t*parseInt(n.slice(2),16);if(n.includes(":")){let i=0;for(let r of n.split(":"))i=i*60+Number(r);return t*i}return n!=="0"&&n[0]==="0"?t*parseInt(n,8):t*parseInt(n,10)}function ei(e){return zr.test(e)}function Hr(e){if(!ei(e))return $;let n=qr(e);return Number.isFinite(n)?n:$}var Pt=O("tag:yaml.org,2002:int",{implicit:!0,implicitFirstChars:["-","+",..."0123456789"],resolve:Hr,checkPattern:ei,identify:e=>Number.isInteger(e)&&!Object.is(e,-0)&&e.toString(10).indexOf("e")<0,represent:e=>e.toString(10)}),Kr=new RegExp("^(?:[-+]?[0-9]+(?:\\.[0-9]*)?(?:[eE][-+]?[0-9]+)?|[-+]?\\.[0-9]+(?:[eE][-+]?[0-9]+)?|[-+]?\\.(?:inf|Inf|INF)|\\.(?:nan|NaN|NAN))$"),Yr=new RegExp("^(?:[-+]?\\.(?:inf|Inf|INF)|\\.(?:nan|NaN|NAN))$");function ti(e){return Kr.test(e)}function Wr(e){if(!ti(e))return $;let n=e.toLowerCase(),t=n[0]==="-"?-1:1;if("+-".includes(n[0])&&(n=n.slice(1)),n===".inf")return t===1?Number.POSITIVE_INFINITY:Number.NEGATIVE_INFINITY;if(n===".nan")return NaN;let i=t*parseFloat(n);return Number.isFinite(i)||Yr.test(e)?i:$}function jr(e){if(isNaN(e))return".nan";if(e===Number.POSITIVE_INFINITY)return".inf";if(e===Number.NEGATIVE_INFINITY)return"-.inf";if(Object.is(e,-0))return"-0.0";let n=e.toString(10);return/^[-+]?[0-9]+e/.test(n)?n.replace("e",".e"):n}var ni=O("tag:yaml.org,2002:float",{implicit:!0,implicitFirstChars:["-","+",".",..."0123456789"],resolve:Wr,checkPattern:ti,identify:e=>typeof e=="number"&&(!Number.isInteger(e)||Object.is(e,-0)||e.toString(10).indexOf("e")>=0),represent:jr}),Gr=new RegExp("^-?(?:0|[1-9][0-9]*)(?:\\.[0-9]*)?(?:[eE][-+]?[0-9]+)?$"),Vr=new RegExp("^(?:[-+]?[0-9]+(?:\\.[0-9]*)?(?:[eE][-+]?[0-9]+)?|[-+]?\\.[0-9]+(?:[eE][-+]?[0-9]+)?|[-+]?\\.(?:inf|Inf|INF)|\\.(?:nan|NaN|NAN))$");function ii(e){return Gr.test(e)}function Zr(e,n){if(n){if(!Vr.test(e))return $;let i=e.toLowerCase(),r=i[0]==="-"?-1:1;if("+-".includes(i[0])&&(i=i.slice(1)),i===".inf")return r===1?Number.POSITIVE_INFINITY:Number.NEGATIVE_INFINITY;if(i===".nan")return NaN;let s=r*parseFloat(i);return Number.isFinite(s)?s:$}if(!ii(e))return $;let t=Number(e);return Number.isFinite(t)?t:$}function Qr(e){if(isNaN(e))return".nan";if(e===Number.POSITIVE_INFINITY)return".inf";if(e===Number.NEGATIVE_INFINITY)return"-.inf";if(Object.is(e,-0))return"-0.0";let n=e.toString(10);return/^[-+]?[0-9]+e/.test(n)?n.replace("e",".e"):n}var Jr=O("tag:yaml.org,2002:float",{implicit:!0,implicitFirstChars:["-",..."0123456789"],resolve:Zr,checkPattern:ii,identify:e=>typeof e=="number"&&(!Number.isInteger(e)||Object.is(e,-0)||e.toString(10).indexOf("e")>=0),represent:Qr}),Xr=new RegExp("^(?:[-+]?(?:(?:[0-9][0-9_]*)?\\.[0-9_]*)(?:[eE][-+][0-9]+)?|[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+\\.[0-9_]*|[-+]?\\.(?:inf|Inf|INF)|\\.(?:nan|NaN|NAN))$"),es=new RegExp("^(?:[-+]?\\.(?:inf|Inf|INF)|\\.(?:nan|NaN|NAN))$");function ri(e){return Xr.test(e)}function ts(e){if(!ri(e))return $;let n=e.toLowerCase().replace(/_/g,""),t=n[0]==="-"?-1:1;if("+-".includes(n[0])&&(n=n.slice(1)),n===".inf")return t===1?Number.POSITIVE_INFINITY:Number.NEGATIVE_INFINITY;if(n===".nan")return NaN;let i=0;if(n.includes(":")){for(let r of n.split(":"))i=i*60+Number(r);i*=t}else i=t*parseFloat(n);return Number.isFinite(i)||es.test(e)?i:$}function ns(e){if(isNaN(e))return".nan";if(e===Number.POSITIVE_INFINITY)return".inf";if(e===Number.NEGATIVE_INFINITY)return"-.inf";if(Object.is(e,-0))return"-0.0";let n=e.toString(10);return/^[-+]?[0-9]+e/.test(n)?n.replace("e",".e"):n}var Rt=O("tag:yaml.org,2002:float",{implicit:!0,implicitFirstChars:["-","+",".",..."0123456789"],resolve:ts,checkPattern:ri,identify:e=>typeof e=="number"&&(!Number.isInteger(e)||Object.is(e,-0)||e.toString(10).indexOf("e")>=0),represent:ns}),is=O("tag:yaml.org,2002:merge",{implicit:!0,implicitFirstChars:["<"],resolve:(e,n)=>e==="<<"||n&&e===""?"<<":$,identify:()=>!1}),rs=/^[A-Za-z0-9+/]*={0,2}$/;function ss(e){let n=e.replace(/\s/g,"");if(n.length%4!==0||!rs.test(n))return $;let t=atob(n),i=new Uint8Array(t.length);for(let r=0;r<t.length;r++)i[r]=t.charCodeAt(r);return i}function os(e){let n="";for(let t=0;t<e.length;t++)n+=String.fromCharCode(e[t]);return btoa(n)}var as=O("tag:yaml.org,2002:binary",{resolve:ss,identify:e=>Object.prototype.toString.call(e)==="[object Uint8Array]",represent:os}),si=new RegExp("^([0-9][0-9][0-9][0-9])-([0-9][0-9])-([0-9][0-9])$"),oi=new RegExp("^([0-9][0-9][0-9][0-9])-([0-9][0-9]?)-([0-9][0-9]?)(?:[Tt]|[ \\t]+)([0-9][0-9]?):([0-9][0-9]):([0-9][0-9])(?:\\.([0-9]*))?(?:[ \\t]*(Z|([-+])([0-9][0-9]?)(?::([0-9][0-9]))?))?$");function Pn(e,n,t,i=0,r=0,s=0,o=0){let a=new Date(Date.UTC(e,n,t,i,r,s,o));return a.setUTCFullYear(e,n,t),a}function ls(e){return si.test(e)||oi.test(e)}function cs(e){let n=si.exec(e);if(n===null&&(n=oi.exec(e)),n===null)return $;let t=+n[1],i=+n[2]-1,r=+n[3];if(!n[4]){let u=Pn(t,i,r);return u.getUTCFullYear()!==t||u.getUTCMonth()!==i||u.getUTCDate()!==r?$:u}let s=+n[4],o=+n[5],a=+n[6],l=0;if(s>23||o>59||a>59)return $;if(n[7]){let u=n[7].slice(0,3);for(;u.length<3;)u+="0";l=+u}let c=Pn(t,i,r,s,o,a,l);if(c.getUTCFullYear()!==t||c.getUTCMonth()!==i||c.getUTCDate()!==r)return $;if(n[9]){let u=+n[10],p=+(n[11]||0);if(u>23||p>59)return $;let f=(u*60+p)*6e4;c.setTime(c.getTime()-(n[9]==="-"?-f:f))}return c}var ds=O("tag:yaml.org,2002:timestamp",{implicit:!0,implicitFirstChars:[..."0123456789"],resolve:cs,checkPattern:ls,identify:e=>{if(!(e instanceof Date))return!1;let n=e.getUTCFullYear();return n>=0&&n<=9999},represent:e=>e.toISOString()}),us=Kt("tag:yaml.org,2002:seq",{create:()=>[],addItem:(e,n)=>{e.push(n)},identify:Array.isArray});function st(e){if(e===null||typeof e!="object"||Array.isArray(e))return!1;let n=Object.getPrototypeOf(e);return n===null||n===Object.prototype}function Ft(e,n){let t={};for(let i of n)e[i]!==void 0&&(t[i]=e[i]);return t}var hs=Kt("tag:yaml.org,2002:omap",{create:()=>({list:[],seen:new Set}),addItem:(e,n)=>{let t;if(n instanceof Map){if(n.size!==1)return"cannot resolve an ordered map item";t=n.keys().next().value}else if(st(n)){let i=Object.keys(n);if(i.length!==1)return"cannot resolve an ordered map item";t=i[0]}else return"cannot resolve an ordered map item";return e.seen.has(t)?"duplicate key in ordered map":(e.seen.add(t),e.list.push(n),"")},finalize:e=>e.list,identify:()=>!1}),ps=Kt("tag:yaml.org,2002:pairs",{create:()=>[],addItem:(e,n)=>{if(n instanceof Map)return n.size!==1?"cannot resolve a pairs item":(e.push(n.entries().next().value),"");if(Object.prototype.toString.call(n)!=="[object Object]")return"cannot resolve a pairs item";let t=n,i=Object.keys(t);return i.length!==1?"cannot resolve a pairs item":(e.push([i[0],t[i[0]]]),"")},identify:()=>!1}),fs=rt("tag:yaml.org,2002:map",{create:()=>({}),identify:st,represent:e=>{let n=new Map;for(let t of Object.keys(e))n.set(t,e[t]);return n},addPair:(e,n,t)=>{if(n!==null&&typeof n=="object")return"object-based map does not support complex keys";let i=String(n);return i==="__proto__"?Object.defineProperty(e,i,{value:t,enumerable:!0,configurable:!0,writable:!0}):e[i]=t,""},has:(e,n)=>n!==null&&typeof n=="object"?!1:Object.prototype.hasOwnProperty.call(e,String(n)),keys:e=>Object.keys(e),get:(e,n)=>{let t=String(n);return Object.prototype.hasOwnProperty.call(e,t)?e[t]:null}}),ms=rt("tag:yaml.org,2002:set",{create:()=>new Set,identify:e=>e instanceof Set,represent:e=>{let n=new Map;for(let t of e)n.set(t,null);return n},addPair:(e,n,t)=>t!==null?"cannot resolve a set item":(e.add(n),""),has:(e,n)=>e.has(n),keys:e=>e.keys(),get:()=>null});function gs(){return{scalar:Object.create(null),sequence:Object.create(null),mapping:Object.create(null)}}function vs(){return{scalar:[],sequence:[],mapping:[]}}function ys(e){let n=[];for(let t of e){let i=n.length;for(let r=0;r<n.length;r++){let s=n[r];if(s.nodeKind===t.nodeKind&&s.tagName===t.tagName&&s.matchByTagPrefix===t.matchByTagPrefix){i=r;break}}n[i]=t}return n}var ot=class ai{tags;implicitScalarTags;implicitScalarByFirstChar;implicitScalarAnyFirstChar;defaultScalarTag;defaultSequenceTag;defaultMappingTag;exact;prefix;constructor(n){let t=ys(n),i=[],r=gs(),s=vs();for(let u of t){if(u.nodeKind==="scalar"&&u.implicit){if(u.matchByTagPrefix)throw new Error("Implicit scalar tags cannot match by tag prefix");i.push(u)}switch(u.nodeKind){case"scalar":u.matchByTagPrefix?s.scalar.push(u):r.scalar[u.tagName]=u;break;case"sequence":u.matchByTagPrefix?s.sequence.push(u):r.sequence[u.tagName]=u;break;case"mapping":u.matchByTagPrefix?s.mapping.push(u):r.mapping[u.tagName]=u}}let o=i.filter(u=>u.implicitFirstChars===null),a=new Set;for(let u of i)if(u.implicitFirstChars!==null)for(let p of u.implicitFirstChars)a.add(p);let l=new Map;for(let u of a)l.set(u,i.filter(p=>p.implicitFirstChars===null||p.implicitFirstChars.indexOf(u)!==-1));let c=r.scalar["tag:yaml.org,2002:str"];if(!c)throw new Error("schema does not define the default scalar tag (tag:yaml.org,2002:str)");this.tags=t,this.implicitScalarTags=i,this.implicitScalarByFirstChar=l,this.implicitScalarAnyFirstChar=o,this.defaultScalarTag=c,this.defaultSequenceTag=r.sequence["tag:yaml.org,2002:seq"],this.defaultMappingTag=r.mapping["tag:yaml.org,2002:map"],this.exact=r,this.prefix=s}lookupScalarTag(n){let t=this.exact.scalar[n];if(t)return t;for(let i of this.prefix.scalar)if(n.startsWith(i.tagName))return i}lookupSequenceTag(n){let t=this.exact.sequence[n];if(t)return t;for(let i of this.prefix.sequence)if(n.startsWith(i.tagName))return i}lookupMappingTag(n){let t=this.exact.mapping[n];if(t)return t;for(let i of this.prefix.mapping)if(n.startsWith(i.tagName))return i}resolveImplicitScalarTag(n){let t=this.implicitScalarByFirstChar.get(n.charAt(0))??this.implicitScalarAnyFirstChar;for(let r of t){let s=r.resolve(n,!1,r.tagName);if(s!==$)return{value:s,tag:r}}let i=this.defaultScalarTag;return{value:i.resolve(n,!1,i.tagName),tag:i}}checkImplicitScalarTag(n){let t=this.implicitScalarByFirstChar.get(n.charAt(0))??this.implicitScalarAnyFirstChar;for(let i of t)if(i.checkPattern(n))return i;return this.defaultScalarTag}withTags(...n){let t=[];for(let i of n)t=t.concat(i);return new ai([...this.tags,...t])}},Yt=new ot([vr,us,fs]),Za=new ot([...Yt.tags,_r,xr,Br,Jr]),ws=new ot([...Yt.tags,wr,Sr,Jn,ni]),_s=new ot([...Yt.tags,$r,Or,Pt,Rt,ds,is,as,hs,ps,ms]),bs=_s.withTags({...Pt,checkPattern:e=>Pt.checkPattern(e)||Jn.checkPattern(e)},{...Rt,checkPattern:e=>Rt.checkPattern(e)||ni.checkPattern(e)}),Qa=rt("tag:yaml.org,2002:map",{create:()=>new Map,addPair:(e,n,t)=>(e.set(n,t),""),has:(e,n)=>e.has(n),keys:e=>e.keys(),get:(e,n)=>e.get(n),identify:e=>e instanceof Map||st(e),represent:e=>{if(e instanceof Map)return e;let n=new Map,t=e;for(let i of Object.keys(t))n.set(i,t[i]);return n}}),$s=20,Rn=256;function Fn(e){if(Array.isArray(e)){let n="";for(let t=0;t<e.length;t++){if(t===$s||n.length===Rn)return n+"...";let i=e[t];if(Array.isArray(i))return null;t>0&&(n+=",");let r=Rn-n.length;if(i==null)i="";else if(typeof i=="object"){let o=Object.prototype.toString.call(i);o==="[object Object]"?i="[object Object]":o==="[object Uint8Array]"&&(i="[Binary]")}let s=String(i);if(s.length>r)return n+s.slice(0,r)+"...";n+=s}return n}if(typeof e=="object"&&e!==null){let n=Object.prototype.toString.call(e);if(n==="[object Object]")return"[object Object]";if(n==="[object Uint8Array]")return null}return String(e)}var Ja=rt("tag:yaml.org,2002:map",{create:()=>({}),identify:st,represent:e=>{let n=new Map;for(let t of Object.keys(e))n.set(t,e[t]);return n},addPair:(e,n,t)=>{let i=Fn(n);return i===null?Array.isArray(n)?"nested arrays are not supported inside keys":"binary keys are not supported":(i==="__proto__"?Object.defineProperty(e,i,{value:t,enumerable:!0,configurable:!0,writable:!0}):e[i]=t,"")},has:(e,n)=>{let t=Fn(n);return t!==null&&Object.prototype.hasOwnProperty.call(e,t)},keys:e=>Object.keys(e),get:(e,n)=>{let t=String(n);return Object.prototype.hasOwnProperty.call(e,t)?e[t]:null}}),ks={maxLength:79,indent:1,linesBefore:3,linesAfter:2};function Et(e,n,t,i,r){let s="",o="",a=Math.floor(r/2)-1;return i-n>a&&(s=" ... ",n=i-a+s.length),t-i>a&&(o=" ...",t=i+a-o.length),{str:s+e.slice(n,t).replace(/\t/g,"\u2192")+o,pos:i-n+s.length}}function xt(e,n){return" ".repeat(Math.max(n-e.length,0))+e}function As(e,n){if(!e.buffer)return null;let t={...ks,...n},i=/\r?\n|\r|\0/g,r=[0],s=[],o,a=-1;for(;o=i.exec(e.buffer);)s.push(o.index),r.push(o.index+o[0].length),e.position<=o.index&&a<0&&(a=r.length-2);a<0&&(a=r.length-1);let l="",c=Math.min(e.line+t.linesAfter,s.length).toString().length,u=t.maxLength-(t.indent+c+3);for(let f=1;f<=t.linesBefore&&!(a-f<0);f++){let v=Et(e.buffer,r[a-f],s[a-f],e.position-(r[a]-r[a-f]),u);l=`${" ".repeat(t.indent)}${xt((e.line-f+1).toString(),c)} | ${v.str}
${l}`}let p=Et(e.buffer,r[a],s[a],e.position,u);l+=`${" ".repeat(t.indent)}${xt((e.line+1).toString(),c)} | ${p.str}
`,l+=`${"-".repeat(t.indent+c+3+p.pos)}^
`;for(let f=1;f<=t.linesAfter&&!(a+f>=s.length);f++){let v=Et(e.buffer,r[a+f],s[a+f],e.position-(r[a]-r[a+f]),u);l+=`${" ".repeat(t.indent)}${xt((e.line+f+1).toString(),c)} | ${v.str}
`}return l.replace(/\n$/,"")}function Mn(e,n){let t="";return e.mark?(e.mark.name&&(t+=`in "${e.mark.name}" `),t+=`(${e.mark.line+1}:${e.mark.column+1})`,!n&&e.mark.snippet&&(t+=`

${e.mark.snippet}`),`${e.reason} ${t}`):e.reason}var Q=class li extends Error{reason;mark;constructor(n,t){super(),this.name="YAMLException",this.reason=n,this.mark=t,this.message=Mn(this,!1),Error.captureStackTrace&&Error.captureStackTrace(this,this.constructor)}toString(n){return`${this.name}: ${Mn(this,n)}`}static throwAt(n,t,i,r=""){let s=0,o=0;for(let l=0;l<t;l++){let c=n.charCodeAt(l);c===10?(s++,o=l+1):c===13&&(s++,n.charCodeAt(l+1)===10&&l++,o=l+1)}let a={name:r,buffer:n,position:t,line:s,column:t-o};throw a.snippet=As(a),new li(i,a)}},A={DOCUMENT:1,SEQUENCE:2,MAPPING:3,SCALAR:4,ALIAS:5,POP:6},g={PLAIN:1,SINGLE_QUOTED:2,DOUBLE_QUOTED:3,LITERAL_BLOCK:4,FOLDED_BLOCK:5},P={BLOCK:1,FLOW:2},F={CLIP:1,STRIP:2,KEEP:3},Ss=-1;function Dn(e){switch(e){case 48:return"\0";case 97:return"\x07";case 98:return"\b";case 116:return"	";case 9:return"	";case 110:return`
`;case 118:return"\v";case 102:return"\f";case 114:return"\r";case 101:return"\x1B";case 32:return" ";case 34:return'"';case 47:return"/";case 92:return"\\";case 78:return"\x85";case 95:return"\xA0";case 76:return"\u2028";case 80:return"\u2029";default:return""}}var ci=new Array(256),di=new Array(256);for(let e=0;e<256;e++)ci[e]=Dn(e)?1:0,di[e]=Dn(e);function Ts(e){return e<=65535?String.fromCharCode(e):String.fromCharCode((e-65536>>10)+55296,(e-65536&1023)+56320)}function Es(e){return e>=48&&e<=57?e-48:(e|32)-97+10}function xs(e){return e===120?2:e===117?4:8}function et(e,n,t){let i=0;for(;n<t;){let r=e.charCodeAt(n);if(r===10)i++,n++;else if(r===13)i++,n++,e.charCodeAt(n)===10&&n++;else if(r===32||r===9)n++;else break}return{position:n,breaks:i}}function Wt(e){return e===1?" ":`
`.repeat(e-1)}function Cs(e,n,t){let i="",r=n,s=n,o=n;for(;r<t;){let a=e.charCodeAt(r);if(a===10||a===13){i+=e.slice(s,o);let l=et(e,r,t);i+=Wt(l.breaks),r=s=o=l.position}else r++,a!==32&&a!==9&&(o=r)}return i+e.slice(s,o)}function Ns(e,n,t){let i="",r=n,s=n,o=n;for(;r<t;){let a=e.charCodeAt(r);if(a===39)i+=e.slice(s,r)+"'",r+=2,s=o=r;else if(a===10||a===13){i+=e.slice(s,o);let l=et(e,r,t);i+=Wt(l.breaks),r=s=o=l.position}else r++,a!==32&&a!==9&&(o=r)}return i+e.slice(s,t)}function Os(e,n,t){let i="",r=n,s=n,o=n;for(;r<t;){let a=e.charCodeAt(r);if(a===92){i+=e.slice(s,r),r++;let l=e.charCodeAt(r);if(l===10||l===13){let c=et(e,r,t);i+=`
`.repeat(c.breaks-1),r=c.position}else if(l<256&&ci[l])i+=di[l],r++;else{let c=xs(l),u=0;for(;c>0;c--){r++;let p=Es(e.charCodeAt(r));u=(u<<4)+p}i+=Ts(u),r++}s=o=r}else if(a===10||a===13){i+=e.slice(s,o);let l=et(e,r,t);i+=Wt(l.breaks),r=s=o=l.position}else r++,a!==32&&a!==9&&(o=r)}return i+e.slice(s,t)}function Un(e,n,t,i,r,s){let o=i<0?0:i,a=e.slice(n,t).replace(/\r\n?/g,`
`),l=a===""?[]:(a.endsWith(`
`)?a.slice(0,-1):a).split(`
`),c="",u=!1,p=0,f=!1;for(let v of l){let y=0;for(;y<o&&v.charCodeAt(y)===32;)y++;if(i<0||y>=v.length){p++;continue}let w=v.slice(o),S=w.charCodeAt(0);s?S===32||S===9?(f=!0,c+=`
`.repeat(u?1+p:p)):f?(f=!1,c+=`
`.repeat(p+1)):p===0?u&&(c+=" "):c+=`
`.repeat(p):c+=`
`.repeat(u?1+p:p),c+=w,u=!0,p=0}return r===F.KEEP?c+=`
`.repeat(u?1+p:p):r!==F.STRIP&&u&&(c+=`
`),c}function Ls(e,n){if(n.valueStart===Ss)return"";let{valueStart:t,valueEnd:i}=n;if(n.fast)return e.slice(t,i);switch(n.style){case g.SINGLE_QUOTED:return Ns(e,t,i);case g.DOUBLE_QUOTED:return Os(e,t,i);case g.LITERAL_BLOCK:return Un(e,t,i,n.indent,n.chomping,!1);case g.FOLDED_BLOCK:return Un(e,t,i,n.indent,n.chomping,!0);default:return Cs(e,t,i)}}var Is=Object.assign(Object.create(null),{"!":"!","!!":"tag:yaml.org,2002:"}),ui="-#;/?:@&=+$_.~*'()",Ps=ui+"!,[]",Bn="0123456789ABCDEF";function Y(e){return"%"+Bn[e>>4]+Bn[e&15]}function Ct(e,n){let t=n?ui:Ps,i="";for(let r=0;r<e.length;r++){let s=e.charCodeAt(r);if(s>=48&&s<=57||s>=65&&s<=90||s>=97&&s<=122||t.includes(e[r])){i+=e[r];continue}s>=55296&&s<=56319&&(s=65536+((s&1023)<<10)+(e.charCodeAt(++r)&1023)),s<128?i+=Y(s):s<2048?i+=Y(192|s>>6)+Y(128|s&63):s<65536?i+=Y(224|s>>12)+Y(128|s>>6&63)+Y(128|s&63):i+=Y(240|s>>18)+Y(128|s>>12&63)+Y(128|s>>6&63)+Y(128|s&63)}return i}function Nt(e){let n="",t=0;for(;t<e.length;){if(e.charCodeAt(t)!==37){n+=e[t++];continue}let i=parseInt(e.slice(t+1,t+3),16);if(t+=3,i>=192){let r=i<224?1:i<240?2:3;for(i&=(1<<6-r)-1;r-- >0;)i=i<<6|parseInt(e.slice(t+1,t+3),16)&63,t+=3}i<65536?n+=String.fromCharCode(i):(i-=65536,n+=String.fromCharCode(55296|i>>10,56320|i&1023))}return n}function hi(e,n){if(e.startsWith("!<")&&e.endsWith(">"))return Nt(e.slice(2,-1));let t=e.indexOf("!",1),i=t===-1?"!":e.slice(0,t+1);return Nt(n?.[i]??Is[i]??i)+Nt(e.slice(i.length))}function pi(e){let n=e;return n.charCodeAt(0)===33?(n=n.slice(1),`!${Ct(n,!0)}`):n.slice(0,18)==="tag:yaml.org,2002:"?`!!${Ct(n.slice(18),!0)}`:`!<${Ct(n,!1)}>`}var ge=-1,Rs="tag:yaml.org,2002:merge",jt={filename:"",schema:ws,json:!1,maxTotalMergeKeys:1e4,maxAliases:-1};function Fs(e){return"tagStart"in e&&e.tagStart!==ge?e.tagStart:"anchorStart"in e&&e.anchorStart!==ge?e.anchorStart:"valueStart"in e&&e.valueStart!==ge?e.valueStart:"start"in e?e.start:0}function x(e,n){Q.throwAt(e.source,e.position,n,e.filename)}function fi(e,n,t,i){try{return t.finalize(i)}catch(r){if(r instanceof Q)throw r;Q.throwAt(e.source,n,r instanceof Error?r.message:String(r),e.filename)}}function Ms(e,n){let t=Ls(e.source,n),i=n.tagStart===ge?"":e.source.slice(n.tagStart,n.tagEnd),r=e.schema.defaultScalarTag;if(i!==""){if(i==="!")return{value:t,tag:r};let s=hi(i,e.tagHandlers),o=e.schema.lookupScalarTag(s);if(o){let l=o.resolve(t,!0,s);return l===$&&x(e,`cannot resolve a node with !<${s}> explicit tag`),{value:l,tag:o}}let a=e.schema.lookupMappingTag(s)??e.schema.lookupSequenceTag(s);if(a){t!==""&&x(e,`cannot resolve a node with !<${s}> explicit tag`);let l=a.create(s);return{value:a.carrierIsResult?l:fi(e,e.position,a,l),tag:a}}x(e,`unknown scalar tag !<${s}>`)}return n.style===g.PLAIN?e.schema.resolveImplicitScalarTag(t):{value:r.resolve(t,!1,r.tagName),tag:r}}function zn(e,n,t){let i=n.tagStart===ge?"":e.source.slice(n.tagStart,n.tagEnd);return i===""||i==="!"?t:hi(i,e.tagHandlers)}function mi(e){return e.nodeKind==="mapping"}function qn(e){e.totalMergeKeys++,e.maxTotalMergeKeys!==-1&&e.totalMergeKeys>e.maxTotalMergeKeys&&x(e,`merge keys exceeded maxTotalMergeKeys (${e.maxTotalMergeKeys})`)}function Hn(e,n,t,i){qn(e);for(let r of i.keys(t)){if(qn(e),n.tag.has(n.value,r))continue;let s=n.tag.addPair(n.value,r,i.get(t,r));s&&x(e,s),n.overridable??=new Set,n.overridable.add(r)}}function Ds(e,n,t,i){if(e.position=n.keyPosition,mi(i))Hn(e,n,t,i);else if(i.nodeKind==="sequence"&&Array.isArray(t)){t.length>100&&x(e,"abnormal merge sequence size");for(let r of t){let s=e.nodeTags.get(r);s||x(e,"cannot merge mappings; the provided source object is unacceptable"),Hn(e,n,r,s)}}else x(e,"cannot merge mappings; the provided source object is unacceptable")}function Us(e,n,t,i,r){if(e.position=n.keyPosition,n.keyIsMerge){Ds(e,n,i,r);return}!e.json&&n.tag.has(n.value,t)&&!n.overridable?.has(t)&&x(e,"duplicated mapping key");let s=n.tag.addPair(n.value,t,i);s&&x(e,s),n.overridable?.delete(t)}function Ot(e,n,t){let i=e.frames[e.frames.length-1];if(i.kind==="document")i.value=n,i.hasValue=!0;else if(i.kind==="sequence"){mi(t)&&e.nodeTags.set(n,t);let r=i.tag.addItem(i.value,n,i.index++);r&&x(e,r)}else if(i.hasKey){let r=i.key;i.key=void 0,i.hasKey=!1,Us(e,i,r,n,t)}else i.key=n,i.keyPosition=e.position,i.hasKey=!0,i.keyIsMerge=t.tagName===Rs}function Lt(e,n,t,i,r){if(n.anchorStart!==ge){let s={value:t,tag:i,isValueFinal:r};return e.anchors.set(e.source.slice(n.anchorStart,n.anchorEnd),s),s}return null}function Bs(e,n){let t={...jt,...n,events:e,documents:[],eventIndex:0,position:0,frames:[],anchors:new Map,nodeTags:new Map,tagHandlers:Object.create(null),totalMergeKeys:0,aliasCount:0};for(;t.eventIndex<t.events.length;){let i=t.events[t.eventIndex++];switch(t.position=Fs(i),i.type){case A.DOCUMENT:t.anchors=new Map,t.nodeTags=new Map,t.aliasCount=0,t.tagHandlers=Object.create(null);for(let r of i.directives)r.kind==="tag"&&(t.tagHandlers[r.handle]=r.prefix);t.frames.push({kind:"document",position:t.position,value:void 0,hasValue:!1});break;case A.SCALAR:{let{value:r,tag:s}=Ms(t,i);Lt(t,i,r,s,!0),Ot(t,r,s);break}case A.SEQUENCE:{let r=zn(t,i,"tag:yaml.org,2002:seq"),s=t.schema.lookupSequenceTag(r);s||x(t,`unknown sequence tag !<${r}>`);let o=s.create(r),a=Lt(t,i,o,s,s.carrierIsResult);t.frames.push({kind:"sequence",position:t.position,value:o,tag:s,anchor:a,index:0});break}case A.MAPPING:{let r=zn(t,i,"tag:yaml.org,2002:map"),s=t.schema.lookupMappingTag(r);s||x(t,`unknown mapping tag !<${r}>`);let o=s.create(r),a=Lt(t,i,o,s,s.carrierIsResult);t.frames.push({kind:"mapping",position:t.position,value:o,tag:s,anchor:a,key:void 0,keyPosition:t.position,hasKey:!1,keyIsMerge:!1,overridable:null});break}case A.ALIAS:{t.maxAliases!==-1&&++t.aliasCount>t.maxAliases&&x(t,`aliases exceeded maxAliases (${t.maxAliases})`);let r=t.source.slice(i.anchorStart,i.anchorEnd),s=t.anchors.get(r);s||x(t,`unidentified alias "${r}"`),s.isValueFinal||x(t,`recursive alias "${r}" is not supported for tag ${s.tag.tagName} because it uses finalize()`),Ot(t,s.value,s.tag);break}case A.POP:{let r=t.frames.pop();if(r.kind==="mapping"&&r.hasKey&&(t.position=r.keyPosition,x(t,"incomplete mapping pair in event stream")),r.kind==="document")t.documents.push(r.value);else{let s=r.tag.carrierIsResult?r.value:fi(t,r.position,r.tag,r.value);r.anchor&&(r.anchor.value=s,r.anchor.isValueFinal=!0),Ot(t,s,r.tag)}break}}}return t.documents}var b=-1,gi=Object.prototype.hasOwnProperty,_e=1,vi=2,yi=3,tt=4,zs=/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x84\x86-\x9F\uFFFE\uFFFF]|[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?:[^\uD800-\uDBFF]|^)[\uDC00-\uDFFF]/,qs=/[,\[\]{}]/,wi=/^(?:!|!!|![0-9A-Za-z-]+!)$/,Mt=String.raw`(?:%[0-9A-Fa-f]{2}|[0-9A-Za-z\-#;/?:@&=+$,_.!~*'()\[\]])`,_i=String.raw`(?:%[0-9A-Fa-f]{2}|[0-9A-Za-z\-#;/?:@&=+$.~*'()_])`,Hs=new RegExp(`^(?:${Mt})*$`),Ks=new RegExp(`^(?:${_i})+$`),Ys=new RegExp(`^(?:!(?:${Mt})*|${_i}(?:${Mt})*)$`),Gt={filename:"",maxDepth:100};function Ws(e,n,t){e.events.push({type:A.DOCUMENT,explicitStart:n,explicitEnd:t,directives:e.directives})}function bi(e,n,t,i,r,s,o){e.events.push({type:A.SEQUENCE,start:n,anchorStart:t,anchorEnd:i,tagStart:r,tagEnd:s,style:o})}function $i(e,n,t,i,r,s,o){e.events.push({type:A.MAPPING,start:n,anchorStart:t,anchorEnd:i,tagStart:r,tagEnd:s,style:o})}function Kn(e,n){e.events.splice(n.eventsLength,0,{type:A.MAPPING,start:n.position,anchorStart:b,anchorEnd:b,tagStart:b,tagEnd:b,style:P.FLOW})}function ke(e,n,t,i,r,s,o,a,l=F.CLIP,c=-1,u=!1){e.events.push({type:A.SCALAR,valueStart:n,valueEnd:t,anchorStart:i,anchorEnd:r,tagStart:s,tagEnd:o,style:a,chomping:l,indent:c,fast:u})}function js(e,n,t){e.events.push({type:A.ALIAS,anchorStart:n,anchorEnd:t})}function ve(e){e.events.push({type:A.POP})}function I(e){ke(e,b,b,b,b,b,b,g.PLAIN)}function Yn(){return{anchorStart:b,anchorEnd:b,tagStart:b,tagEnd:b}}function ye(e){return{position:e.position,line:e.line,lineStart:e.lineStart,lineIndent:e.lineIndent,firstTabInLine:e.firstTabInLine,eventsLength:e.events.length}}function we(e,n){e.position=n.position,e.line=n.line,e.lineStart=n.lineStart,e.lineIndent=n.lineIndent,e.firstTabInLine=n.firstTabInLine,e.events.length=n.eventsLength}function m(e,n){Q.throwAt(e.input.slice(0,e.length),e.position,n,e.filename)}function E(e){return e===10||e===13}function Ae(e){return e===9||e===32}function H(e){return Ae(e)||E(e)}function V(e){return e===0||H(e)}function ae(e){return e===44||e===91||e===93||e===123||e===125}function Gs(e){return e>=48&&e<=57?e-48:-1}function Vs(e){if(e>=48&&e<=57)return e-48;let n=e|32;return n>=97&&n<=102?n-97+10:-1}function Zs(e){return e===120?2:e===117?4:e===85?8:0}function Qs(e){return e===48||e===97||e===98||e===116||e===9||e===110||e===118||e===102||e===114||e===101||e===32||e===34||e===47||e===92||e===78||e===95||e===76||e===80}function nt(e){e.input.charCodeAt(e.position)===10?e.position++:(e.position++,e.input.charCodeAt(e.position)===10&&e.position++),e.line++,e.lineStart=e.position,e.lineIndent=0,e.firstTabInLine=-1}function N(e,n){let t=0,i=e.input.charCodeAt(e.position),r=e.position===e.lineStart||H(e.input.charCodeAt(e.position-1));for(;i!==0;){for(;Ae(i);)r=!0,i===9&&e.firstTabInLine===-1&&(e.firstTabInLine=e.position),i=e.input.charCodeAt(++e.position);if(n&&r&&i===35)do i=e.input.charCodeAt(++e.position);while(!E(i)&&i!==0);if(!E(i))break;for(nt(e),t++,r=!0,i=e.input.charCodeAt(e.position);i===32;)e.lineIndent++,i=e.input.charCodeAt(++e.position)}return t}function be(e,n=e.position){let t=e.input.charCodeAt(n);if((t===45||t===46)&&t===e.input.charCodeAt(n+1)&&t===e.input.charCodeAt(n+2)){let i=e.input.charCodeAt(n+3);return i===0||H(i)}return!1}function ki(e){e.position===e.lineStart&&e.input.charCodeAt(e.position)===65279&&(e.position++,e.lineStart=e.position)}function Vt(e){if(e.position!==e.lineStart)return!1;if(be(e))return!0;if(e.input.charCodeAt(e.position)!==65279)return!1;let n=ye(e);ki(e),N(e,!0);let t=e.input.charCodeAt(e.position),i=e.position===e.lineStart&&(t===37||t===45&&be(e));return we(e,n),i}function Wn(e){let n=e.input.charCodeAt(e.position);for(;n!==0&&!E(n);)n=e.input.charCodeAt(++e.position)}function Ai(e,n,t){let i=zs.exec(e.input.slice(n,t));i!==null&&(e.position=n+i.index+i[0].length-1,m(e,"the stream contains non-printable characters"))}function Js(e,n,t){if(e.input.charCodeAt(e.position)!==33)return!1;n.tagStart!==b&&m(e,"duplication of a tag property");let i=e.position,r=!1,s=!1,o="!",a=e.input.charCodeAt(++e.position);a===60?(r=!0,a=e.input.charCodeAt(++e.position)):a===33&&(s=!0,o="!!",a=e.input.charCodeAt(++e.position));let l=e.position,c;if(r){for(;a!==0&&a!==62;)a=e.input.charCodeAt(++e.position);a!==62&&m(e,"unexpected end of the stream within a verbatim tag"),c=e.input.slice(l,e.position),e.position++}else{for(;a!==0&&!H(a)&&!(t&&ae(a));)a===33&&(s?m(e,"tag suffix cannot contain exclamation marks"):(o=e.input.slice(l-1,e.position+1),wi.test(o)||m(e,"named tag handle cannot contain such characters"),s=!0,l=e.position+1)),a=e.input.charCodeAt(++e.position);c=e.input.slice(l,e.position),qs.test(c)&&m(e,"tag suffix cannot contain flow indicator characters")}return c&&!(r?Hs.test(c):Ks.test(c))&&m(e,`tag name cannot contain such characters: ${c}`),!r&&o!=="!"&&o!=="!!"&&!gi.call(e.tagHandlers,o)&&m(e,`undeclared tag handle "${o}"`),n.tagStart=i,n.tagEnd=e.position,!0}function Xs(e,n){if(e.input.charCodeAt(e.position)!==38)return!1;n.anchorStart!==b&&m(e,"duplication of an anchor property"),e.position++;let t=e.position;for(;e.input.charCodeAt(e.position)!==0&&!H(e.input.charCodeAt(e.position))&&!ae(e.input.charCodeAt(e.position));)e.position++;return e.position===t&&m(e,"name of an anchor node must contain at least one character"),n.anchorStart=t,n.anchorEnd=e.position,!0}function eo(e,n){if(e.input.charCodeAt(e.position)!==42)return!1;(n.anchorStart!==b||n.tagStart!==b)&&m(e,"alias node should not have any properties"),e.position++;let t=e.position;for(;e.input.charCodeAt(e.position)!==0&&!H(e.input.charCodeAt(e.position))&&!ae(e.input.charCodeAt(e.position));)e.position++;return e.position===t&&m(e,"name of an alias node must contain at least one character"),js(e,t,e.position),!0}function Dt(e,n){N(e,!1),e.lineIndent<n&&m(e,"deficient indentation")}function to(e,n,t){if(e.input.charCodeAt(e.position)!==39)return!1;e.position++;let i=e.position,r=!0;for(;e.input.charCodeAt(e.position)!==0;){let s=e.input.charCodeAt(e.position);if(s===39){if(e.input.charCodeAt(e.position+1)===39){r=!1,e.position+=2;continue}let o=e.position;return e.position++,ke(e,i,o,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,g.SINGLE_QUOTED,F.CLIP,-1,r),!0}E(s)?(r=!1,Dt(e,n)):e.position===e.lineStart&&be(e)?m(e,"unexpected end of the document within a single quoted scalar"):s!==9&&s<32?m(e,"expected valid JSON character"):e.position++}m(e,"unexpected end of the stream within a single quoted scalar")}function no(e,n,t){if(e.input.charCodeAt(e.position)!==34)return!1;e.position++;let i=e.position,r=!0;for(;e.input.charCodeAt(e.position)!==0;){let s=e.input.charCodeAt(e.position);if(s===34){let o=e.position;return e.position++,ke(e,i,o,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,g.DOUBLE_QUOTED,F.CLIP,-1,r),!0}if(s===92){r=!1;let o=e.position,a=e.input.charCodeAt(++e.position);if(E(a))Dt(e,n);else if(Qs(a))e.position++;else{let l=Zs(a),c=0;for(l===0&&m(e,"unknown escape sequence");l-- >0;){e.position++;let u=Vs(e.input.charCodeAt(e.position));u<0&&m(e,"expected hexadecimal character"),c=c*16+u}c>1114111&&(e.position=o,m(e,"expected a valid Unicode code point")),e.position++}}else E(s)?(r=!1,Dt(e,n)):e.position===e.lineStart&&be(e)?m(e,"unexpected end of the document within a double quoted scalar"):s!==9&&s<32?m(e,"expected valid JSON character"):e.position++}m(e,"unexpected end of the stream within a double quoted scalar")}function io(e,n,t){let i=e.input.charCodeAt(e.position),r=F.CLIP,s=-1,o=!1;if(i!==124&&i!==62)return!1;let a=i===124?g.LITERAL_BLOCK:g.FOLDED_BLOCK;for(e.position++;e.input.charCodeAt(e.position)!==0;){let v=e.input.charCodeAt(e.position),y=Gs(v);if(v===43||v===45)r!==F.CLIP&&m(e,"repeat of a chomping mode identifier"),r=v===43?F.KEEP:F.STRIP,e.position++;else if(y>=0)y===0&&m(e,"bad explicit indentation width of a block scalar; it cannot be less than one"),o&&m(e,"repeat of an indentation width identifier"),s=n+y-1,o=!0,e.position++;else break}let l=!1;for(;Ae(e.input.charCodeAt(e.position));)l=!0,e.position++;l&&e.input.charCodeAt(e.position)===35&&Wn(e),E(e.input.charCodeAt(e.position))?nt(e):e.input.charCodeAt(e.position)!==0&&m(e,"a line break is expected");let c=o?s:-1,u=0,p=e.position,f=e.position;for(;e.input.charCodeAt(e.position)!==0;){let v=e.position,y=0;for(;e.input.charCodeAt(v+y)===32;)y++;let w=e.input.charCodeAt(v+y);if(w===0){c>=0?y>c&&(f=v+y):y>0&&(f=v+y);break}if(Vt(e))break;if(!o&&c===-1&&E(w)&&(u=Math.max(u,y)),!o&&c===-1&&!E(w)&&(w===9&&y<n&&(e.position=v+y,m(e,"tab characters must not be used in indentation")),y>=n&&y<u&&(e.position=v+y,m(e,"bad indentation of a mapping entry"))),c===-1&&w!==0&&!E(w)&&y<n){e.lineIndent=y,e.position=v+y;break}!o&&w!==0&&!E(w)&&c===-1&&(c=y);let S=c===-1?n+1:c;if(w!==0&&!E(w)&&y<S){e.lineIndent=y,e.position=v+y;break}Wn(e),f=e.position,E(e.input.charCodeAt(e.position))&&(nt(e),f=e.position)}return Ai(e,p,f),ke(e,p,f,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,a,r,c),!0}function ro(e,n){let t=e.input.charCodeAt(e.position),i=n===_e;if(t===0||H(t)||t===35||t===38||t===42||t===33||t===124||t===62||t===39||t===34||t===37||t===64||t===96||ae(t))return!1;if(t===63||t===45){let r=e.input.charCodeAt(e.position+1);if(V(r)||i&&ae(r))return!1}return!0}function so(e,n,t,i){if(!ro(e,t))return!1;let r=e.position,s=e.position,o=e.input.charCodeAt(e.position),a=t===_e,l=!1;for(;o!==0&&!Vt(e);){if(o===58){let c=e.input.charCodeAt(e.position+1);if(V(c)||a&&ae(c))break}else if(o===35){if(H(e.input.charCodeAt(e.position-1)))break}else{if(a&&ae(o))break;if(E(o)){let c=e.position,u=e.line,p=e.lineStart,f=e.lineIndent;if(N(e,!1),e.lineIndent>=n){l=!0,o=e.input.charCodeAt(e.position);continue}e.position=c,e.line=u,e.lineStart=p,e.lineIndent=f;break}}Ae(o)||(s=e.position+1),o=e.input.charCodeAt(++e.position)}return s===r?!1:(Ai(e,r,s),ke(e,r,s,i.anchorStart,i.anchorEnd,i.tagStart,i.tagEnd,g.PLAIN,F.CLIP,-1,!l),!0)}function Fe(e,n){let t=e.line;N(e,!0),(e.line>t&&e.lineIndent<n||e.firstTabInLine!==-1&&e.lineIndent<n)&&m(e,"deficient indentation")}function oo(e,n,t){let i=e.input.charCodeAt(e.position),r=i===123,s=e.position,o=!0;if(i!==91&&i!==123)return!1;let a=r?125:93;for(r?$i(e,s,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,P.FLOW):bi(e,s,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,P.FLOW),e.position++;e.input.charCodeAt(e.position)!==0;){Fe(e,n);let l=e.input.charCodeAt(e.position);if(l===a)return e.position++,ve(e),!0;o?l===44&&m(e,"expected the node content, but found ','"):m(e,"missed comma between flow collection entries");let c=!1,u=!1;l===63&&H(e.input.charCodeAt(e.position+1))&&(c=u=!0,e.position+=1,Fe(e,n));let p=e.line,f=ye(e),v=$e(e,n,_e,!1,!0);Fe(e,n),l=e.input.charCodeAt(e.position),(r||u||e.line===p)&&l===58?(c=!0,e.position++,Fe(e,n),r||Kn(e,f),v||I(e),$e(e,n,_e,!1,!0)||I(e),Fe(e,n),r||ve(e)):r&&c?(v||I(e),I(e)):r?I(e):c&&(Kn(e,f),v||I(e),I(e),ve(e)),l=e.input.charCodeAt(e.position),l===44?(o=!0,e.position++):o=!1}m(e,"unexpected end of the stream within a flow collection")}function jn(e,n,t){if(e.firstTabInLine!==-1||e.input.charCodeAt(e.position)!==45||!V(e.input.charCodeAt(e.position+1)))return!1;for(bi(e,e.position,t.anchorStart,t.anchorEnd,t.tagStart,t.tagEnd,P.BLOCK);e.input.charCodeAt(e.position)===45&&V(e.input.charCodeAt(e.position+1));){e.firstTabInLine!==-1&&(e.position=e.firstTabInLine,m(e,"tab characters must not be used in indentation"));let i=e.line;e.position++;let r=N(e,!0)>0;if(e.firstTabInLine!==-1&&e.input.charCodeAt(e.position)===45&&V(e.input.charCodeAt(e.position+1))&&m(e,"bad indentation of a sequence entry"),r&&e.lineIndent<=n?I(e):$e(e,n,yi,!1,!0),N(e,!0),e.lineIndent<n||e.position>=e.length)break;e.lineIndent>n&&m(e,"bad indentation of a sequence entry"),e.line===i&&e.input.charCodeAt(e.position)===45&&V(e.input.charCodeAt(e.position+1))&&m(e,"bad indentation of a sequence entry")}return ve(e),!0}function It(e,n,t,i){let r=!1,s=!1,o=!1,a=!1;if(e.firstTabInLine!==-1)return!1;let l=e.input.charCodeAt(e.position);for(;l!==0;){!r&&e.firstTabInLine!==-1&&(e.position=e.firstTabInLine,m(e,"tab characters must not be used in indentation"));let c=e.input.charCodeAt(e.position+1),u=e.line;if((l===63||l===58)&&V(c))o||($i(e,e.position,i.anchorStart,i.anchorEnd,i.tagStart,i.tagEnd,P.BLOCK),o=!0),l===63?(r&&I(e),s=!0,r=!0):(r||(I(e),s=!0),r=!1),e.position+=1,a=!0;else{r&&(I(e),r=!1);let p=ye(e);if(!$e(e,t,vi,!1,!0))break;if(e.line===u){for(l=e.input.charCodeAt(e.position);Ae(l);)l=e.input.charCodeAt(++e.position);if(l===58)l=e.input.charCodeAt(++e.position),V(l)||m(e,"a whitespace character is expected after the key-value separator within a block mapping"),o||(e.events.splice(p.eventsLength,0,{type:A.MAPPING,start:p.position,anchorStart:i.anchorStart,anchorEnd:i.anchorEnd,tagStart:i.tagStart,tagEnd:i.tagEnd,style:P.BLOCK}),o=!0),s=!0,r=!1,a=!1;else if(s)m(e,"expected ':' after a mapping key");else return i.anchorStart!==b||i.tagStart!==b?(we(e,p),!1):!0}else if(s)m(e,"can not read a block mapping entry; a multiline key may not be an implicit key");else return i.anchorStart!==b||i.tagStart!==b?(we(e,p),!1):!0}if($e(e,n,tt,!0,a)&&(a=!1),r||a&&(I(e),a=!1),N(e,!0),l=e.input.charCodeAt(e.position),(e.line===u||e.lineIndent>n)&&l!==0)m(e,"bad indentation of a mapping entry");else if(e.lineIndent<n)break}return s?(r&&I(e),o&&ve(e),!0):!1}function $e(e,n,t,i,r,s=!0){e.depth>=e.maxDepth&&m(e,`nesting exceeded maxDepth (${e.maxDepth})`),e.depth++;let o=1,a=!1,l=!1,c=null,u=Yn(),p=t===tt||t===yi,f=p,v=p;if(i&&N(e,!0)&&(a=!0,e.lineIndent>n?o=1:e.lineIndent===n?o=0:o=-1),o===1)for(;;){let y=e.input.charCodeAt(e.position);if(y!==33&&y!==38||a&&o!==1)break;if(a&&v&&(u.tagStart!==b||u.anchorStart!==b)){let S=ye(e),z=n+1;if(It(e,e.position-e.lineStart,z,u)&&e.events[S.eventsLength]?.type===A.MAPPING)return e.depth--,!0;we(e,S)}if(a&&(y===33&&u.tagStart!==b||y===38&&u.anchorStart!==b))break;let w=ye(e);if(!Js(e,u,t===_e)&&!Xs(e,u))break;c===null&&(c=w),N(e,!0)?(a=!0,f=v,e.lineIndent>n?o=1:e.lineIndent===n?o=0:o=-1):f=!1}if(f&&(f=a||r),o===1||t===tt){let y=t===_e||t===vi?n:n+1,w=e.position-e.lineStart;if(o===1)if(f&&(jn(e,w,u)||It(e,w,y,u))||oo(e,y,u))l=!0;else{let S=e.input.charCodeAt(e.position);if(c!==null&&s&&v&&!f&&S!==124&&S!==62){let z=ye(e),fe=c.position-c.lineStart;we(e,c),It(e,fe,y,Yn())&&e.events[z.eventsLength]?.type===A.MAPPING?l=!0:we(e,z)}!l&&(p&&io(e,y,u)||to(e,y,u)||no(e,y,u)||eo(e,u)||so(e,y,t,u))&&(l=!0)}else o===0&&(l=f&&jn(e,w,u))}return p=p&&!l,!l&&(u.anchorStart!==b||u.tagStart!==b||p)&&(ke(e,b,b,u.anchorStart,u.anchorEnd,u.tagStart,u.tagEnd,g.PLAIN),l=!0),e.depth--,l||u.anchorStart!==b||u.tagStart!==b}function ao(e){if(e.lineIndent>0||e.input.charCodeAt(e.position)!==37)return!1;e.position++;let n=e.position;for(;e.input.charCodeAt(e.position)!==0&&!H(e.input.charCodeAt(e.position));)e.position++;let t=e.input.slice(n,e.position),i=[];for(t.length===0&&m(e,"directive name must not be less than one character in length");e.input.charCodeAt(e.position)!==0&&!E(e.input.charCodeAt(e.position));){for(;Ae(e.input.charCodeAt(e.position));)e.position++;if(e.input.charCodeAt(e.position)===35||E(e.input.charCodeAt(e.position))||e.input.charCodeAt(e.position)===0)break;let r=e.position;for(;e.input.charCodeAt(e.position)!==0&&!H(e.input.charCodeAt(e.position));)e.position++;i.push(e.input.slice(r,e.position))}if(E(e.input.charCodeAt(e.position))&&nt(e),t==="YAML"){e.directives.some(s=>s.kind==="yaml")&&m(e,"duplication of %YAML directive"),i.length!==1&&m(e,"YAML directive accepts exactly one argument");let r=/^([0-9]+)\.([0-9]+)$/.exec(i[0]);r===null&&m(e,"ill-formed argument of the YAML directive"),parseInt(r[1],10)!==1&&m(e,"unacceptable YAML version of the document"),e.directives.push({kind:"yaml",version:i[0]})}else if(t==="TAG"){i.length!==2&&m(e,"TAG directive accepts exactly two arguments");let[r,s]=i;wi.test(r)||m(e,"ill-formed tag handle (first argument) of the TAG directive"),gi.call(e.tagHandlers,r)&&m(e,`there is a previously declared suffix for "${r}" tag handle`),Ys.test(s)||m(e,"ill-formed tag prefix (second argument) of the TAG directive"),e.tagHandlers[r]=s,e.directives.push({kind:"tag",handle:r,prefix:s})}return!0}function lo(e){e.directives=[],e.tagHandlers=Object.create(null);let n=!1;for(N(e,!0);ao(e);)n=!0,N(e,!0);let t=!1,i=!1,r=!0;if(e.lineIndent===0&&e.input.charCodeAt(e.position)===45&&e.input.charCodeAt(e.position+1)===45&&e.input.charCodeAt(e.position+2)===45&&V(e.input.charCodeAt(e.position+3))){t=!0;let a=e.line;e.position+=3,N(e,!0),r=e.line>a}else n&&m(e,"directives end mark is expected");let s=e.events.length;if(!t&&e.position===e.lineStart&&e.input.charCodeAt(e.position)===46&&be(e)){let a=e.line;e.position+=3,N(e,!0),e.line===a&&e.position<e.length&&m(e,"end of the stream or a document separator is expected");return}if(Ws(e,t,!1),$e(e,e.lineIndent-1,tt,!1,r,r)||I(e),N(e,!0),e.position===e.lineStart&&be(e)&&(i=e.input.charCodeAt(e.position)===46,i)){let a=e.line;e.position+=3,N(e,!0),e.line===a&&e.position<e.length&&m(e,"end of the stream or a document separator is expected")}let o=e.events[s];o?.type===A.DOCUMENT&&(o.explicitEnd=i),ve(e),!i&&e.position<e.length&&!Vt(e)&&m(e,"end of the stream or a document separator is expected")}function co(e,n){let t=e.indexOf("\0");t!==-1&&Q.throwAt(e,t,"null byte is not allowed in input",n?.filename);let i={...Gt,...n,input:[e,"\0"].join(""),length:e.length,position:0,line:0,lineStart:0,lineIndent:0,firstTabInLine:-1,depth:0,directives:[],tagHandlers:Object.create(null),events:[]};for(;i.position<i.length&&(ki(i),N(i,!0),!(i.position>=i.length));){let r=i.position;lo(i),i.position===r&&m(i,"can not read a document")}return i.events}var uo={...Gt,...jt};function ho(e,n={}){let t={...uo,...n},i=String(e),r=Object.keys(Gt),s=Object.keys(jt);return Bs(co(i,Ft(t,r)),{...Ft(t,s),source:i})}function Si(e,n){let t=ho(e,n);if(t.length===0)throw new Q("expected a document, but the input is empty");if(t.length===1)return t[0];throw new Q("expected a single document in the stream, but found more")}var oe=Symbol("INVALID");function po(e){let n=new Set([e.defaultScalarTag,e.defaultSequenceTag,e.defaultMappingTag].filter(s=>s!==void 0)),t=e.implicitScalarTags,i=e.tags.filter(s=>!(s.nodeKind==="scalar"&&s.implicit)&&!n.has(s)),r=e.tags.filter(s=>n.has(s));return[...t.map(s=>({tag:s,implicitTag:!0})),...i.map(s=>({tag:s,implicitTag:!1})),...r.map(s=>({tag:s,implicitTag:!0}))]}function fo(e,n){for(let t=0,i=e.representTypes.length;t<i;t+=1){let{tag:r,implicitTag:s}=e.representTypes[t];if(r.identify(n)){let o;return r.matchByTagPrefix?o=r.representTagName(n):o=r.tagName,{tag:r,tagName:o,implicitTag:s}}}return null}function De(e,n){if(!e.noRefs&&n!==null&&typeof n=="object"){let c=e.refs.get(n);if(c)return c.anchor===void 0&&(c.anchor=`ref_${e.refCounter++}`),{kind:"alias",anchor:c.anchor}}let t=fo(e,n);if(!t){if(n===void 0||e.skipInvalid)return oe;throw new Q(`unacceptable kind of an object to dump ${Object.prototype.toString.call(n)}`)}let{tag:i,tagName:r,implicitTag:s}=t,o=s?r:pi(r);if(i.nodeKind==="scalar")return{kind:"scalar",tag:o,tagged:!s,style:g.PLAIN,value:i.represent(n)};if(i.nodeKind==="sequence"){let c=i.represent(n),u={kind:"sequence",tag:o,tagged:!s,style:P.BLOCK,items:[]};e.noRefs||e.refs.set(n,u);for(let p=0,f=c.length;p<f;p+=1){let v=De(e,c[p]);v===oe&&c[p]===void 0&&(v=De(e,null)),v!==oe&&u.items.push(v)}return u}let a=i.represent(n),l={kind:"mapping",tag:o,tagged:!s,style:P.BLOCK,items:[]};e.noRefs||e.refs.set(n,l);for(let[c,u]of a){let p=De(e,c);if(p===oe)continue;let f=De(e,u);f!==oe&&l.items.push({key:p,value:f})}return l}function mo(e,n,t={}){let i=De({representTypes:po(n),noRefs:t.noRefs??!1,skipInvalid:t.skipInvalid??!1,refs:new Map,refCounter:0},e);return[{contents:i===oe?null:i,directives:[]}]}var go=Symbol("visit:break"),Ti=Symbol("visit:skip");function Xe(e,n,t){let i=n(e,t);if(i===go)return!0;if(i===Ti)return!1;let r=t.depth+1;switch(e.kind){case"sequence":for(let s of e.items)if(Xe(s,n,{depth:r,parent:e,isKey:!1}))return!0;break;case"mapping":for(let{key:s,value:o}of e.items)if(Xe(s,n,{depth:r,parent:e,isKey:!0})||Xe(o,n,{depth:r,parent:e,isKey:!1}))return!0}return!1}function Ei(e,n){for(let t of e)if(t.contents&&Xe(t.contents,n,{depth:0,parent:null,isKey:!1}))return}function at(e,n){return(e&1<<n)!==0}var Gn={applyQuoteFlowKeysOption:vo,doubleQuoteForInvisibles:yo,doubleQuoteWhitespaceOnly:wo,applyForceQuotesOption:_o,tryLongOrMultilineAsBlock:bo,forbidRootBlockScalarWithIndentIndicator:$o,quoteInvalidPlain:ko,fallbackToDoubleQuoted:Ao};function xi(e){return e.presenterOptions.quoteStyle==="single"&&at(e.allowedStylesMask,g.SINGLE_QUOTED)?g.SINGLE_QUOTED:g.DOUBLE_QUOTED}function vo(e){e.presenterOptions.quoteFlowKeys&&(!e.isKey||!e.flowOnly||e.style!==g.PLAIN||(e.style=g.DOUBLE_QUOTED))}function yo(e){e.style===g.PLAIN&&/[\t\x7F-\xA0\u2028\u2029\uFEFF\uFFFE\uFFFF]/.test(e.node.value)&&(e.style=g.DOUBLE_QUOTED)}function wo(e){e.style===g.PLAIN&&/^\s+$/.test(e.node.value)&&(e.style=g.DOUBLE_QUOTED)}function _o(e){e.presenterOptions.forceQuotes&&(e.isKey||e.style!==g.PLAIN||e.node.tag===e.presenterOptions.schema.defaultScalarTag.tagName&&(e.style=e.node.value.includes(`
`)?g.DOUBLE_QUOTED:xi(e)))}function bo(e){if(e.style!==g.PLAIN||e.isKey)return;let n=e.node.value,t=n.indexOf(`
`)!==-1;if(!at(e.allowedStylesMask,g.LITERAL_BLOCK)){t&&(e.style=g.DOUBLE_QUOTED);return}let i=e.presenterOptions.lineWidth;if(i===-1){t&&(e.style=g.LITERAL_BLOCK);return}let r=Math.max(Math.min(i,40),i-e.shiftOfContent),s=0,o=!1;for(;s<=n.length;){let a=n.length,l=n.indexOf(`
`,s);l!==-1&&(a=l);let c=n.slice(s,a);if(c.length>r&&c[0]!==" "&&/ [^ \t]/.test(c)&&(o=!0),l===-1)break;s=l+1}o?e.style=g.FOLDED_BLOCK:t&&(e.style=g.LITERAL_BLOCK)}function $o(e){e.parent===null&&(e.style!==g.LITERAL_BLOCK&&e.style!==g.FOLDED_BLOCK||/^\n* /.test(e.node.value)&&(e.style=g.DOUBLE_QUOTED))}function ko(e){e.style===g.PLAIN&&!at(e.allowedStylesMask,g.PLAIN)&&(e.style=xi(e))}function Ao(e){at(e.allowedStylesMask,e.style)||(e.style=g.DOUBLE_QUOTED)}function Me(e,n){return e|1<<n}var So="[\\x09\\x0A\\x0D\\x20-\\x7E\\x85\\xA0-\\uD7FF\\uE000-\\uFFFD\\u{10000}-\\u{10FFFF}]",To="[\\n\\r]",Eo="\\uFEFF",Zt="[ \\t]",Ci=`(?:(?!(?:${To}|${Eo}))${So})`,lt=`(?:(?!${Zt})${Ci})`,Ni="[\\x09\\x20-\\uD7FF\\uE000-\\uFFFF\\u{10000}-\\u{10FFFF}]",Oi="[-?:,\\[\\]{}#&*!|>'\"%@`]",xo="[,\\[\\]{}]",Ut=lt,Bt=`(?:(?!${xo})${lt})`,Co=`(?:(?:(?!${Oi})${lt})|[?:-](?=${Ut}))`,No=`(?:(?:(?!${Oi})${lt})|[?:-](?=${Bt}))`,Li=`(?:(?:(?![:#])${Ut})|:(?=${Ut}))#*`,Ii=`(?:(?:(?![:#])${Bt})|:(?=${Bt}))#*`,Pi=`(?:${Zt}*${Li})*`,Ri=`(?:${Zt}*${Ii})*`,Fi=`${Co}#*${Pi}`,Mi=`${No}#*${Ri}`,Oo=Fi,Lo=Mi,Io=`\\n+${Li}${Pi}`,Po=`\\n+${Ii}${Ri}`,Ro=`${Fi}(?:${Io})*`,Fo=`${Mi}(?:${Po})*`,Mo=new RegExp(`^(?:${Ro})$`,"u"),Do=new RegExp(`^(?:${Fo})$`,"u"),Uo=new RegExp(`^(?:${Oo})$`,"u"),Bo=new RegExp(`^(?:${Lo})$`,"u"),zo=new RegExp(`^(?:${Ni})*$`,"u"),qo=new RegExp(`^(?:${Ni}|\\n)*$`,"u"),Ho=new RegExp(`^(?:${Ci}|\\n)*$`,"u"),Ko=/^(?:---|\.\.\.)(?=$|[ \t\n\r])/,Qt=/^(?:---|\.\.\.)(?=$|[ \t\n\r])/m;function Yo(e){let n=e.node.value;if(n===""&&!e.node.tagged&&e.node.tag===e.presenterOptions.schema.defaultScalarTag.tagName)return!1;if(n!==""){if(!(e.isKey?e.flowOnly?Bo:Uo:e.flowOnly?Do:Mo).test(n)||e.shiftOfFirstLine===0&&Ko.test(n))return!1;if(e.shiftOfContent===0){let i=n.indexOf(`
`);if(i!==-1){let r=n.slice(i+1);if(Qt.test(r))return!1}}}let t=e.presenterOptions.schema.checkImplicitScalarTag(n).tagName;return!(!e.node.tagged&&t!==e.node.tag||!e.node.tagged&&n==="="&&t===e.presenterOptions.schema.defaultScalarTag.tagName)}function Wo(e){let n=e.node.value;if(!(e.isKey?zo:qo).test(n)||/[ \t]\n|\n[ \t]/.test(n))return!1;if(!e.isKey&&e.shiftOfContent===0){let t=n.indexOf(`
`);if(t!==-1&&Qt.test(n.slice(t+1)))return!1}return!0}function jo(e){if(e.flowOnly||!Ho.test(e.node.value))return!1;let n=e.shiftOfContent-e.shiftOfParent;return!(n<1||n>9&&/^\n* /.test(e.node.value)||e.shiftOfContent===0&&Qt.test(e.node.value))}function Go(e){let n=Me(0,g.DOUBLE_QUOTED);Yo(e)&&(n=Me(n,g.PLAIN)),Wo(e)&&(n=Me(n,g.SINGLE_QUOTED)),jo(e)&&(n=Me(Me(n,g.LITERAL_BLOCK),g.FOLDED_BLOCK)),e.allowedStylesMask=n}function Vo(e){switch(e.style){case g.PLAIN:return Zo(e);case g.SINGLE_QUOTED:return Qo(e);case g.LITERAL_BLOCK:return Jo(e);case g.FOLDED_BLOCK:return Xo(e);case g.DOUBLE_QUOTED:return ea(e)}}function Zo(e){return Di(e.node.value,e.shiftOfContent)}function Qo(e){return`'${Di(e.node.value,e.shiftOfContent).replace(/'/g,"''")}'`}function Jo(e){let n=e.node.value;return"|"+Bi(n,e.shiftOfParent,e.shiftOfContent)+zi(Ui(n,e.shiftOfContent))}function Xo(e){let n=e.node.value,t=e.presenterOptions.lineWidth,i=1/0;return t!==-1&&(i=Math.max(Math.min(t,40),t-e.shiftOfContent)),">"+Bi(n,e.shiftOfParent,e.shiftOfContent)+zi(Ui(na(n,i),e.shiftOfContent))}function ea(e){return`"${sa(e.node.value)}"`}function Di(e,n){let t=e.indexOf(`
`);if(t===-1)return e;let i=" ".repeat(n),r=e.slice(0,t),s=/(\n+)([^\n]*)/g;s.lastIndex=t;let o;for(;o=s.exec(e);){let a=o[1].length,l=o[2];r+=`
`.repeat(a+1)+i+l}return r}function Ui(e,n){let t=" ".repeat(n),i=0,r="",s=e.length;for(;i<s;){let o,a=e.indexOf(`
`,i);a===-1?(o=e.slice(i),i=s):(o=e.slice(i,a+1),i=a+1),o.length&&o!==`
`&&(r+=t),r+=o}return r}function ta(e){return/^\n* /.test(e)}function Bi(e,n,t){let i=ta(e)?String(t-n):"",r=e[e.length-1]===`
`;return`${i}${r&&(e[e.length-2]===`
`||e===`
`)?"+":r?"":"-"}
`}function zi(e){return e[e.length-1]===`
`?e.slice(0,-1):e}function zt(e){return e===" "||e==="	"}function Vn(e,n){if(e===""||zt(e[0]))return e;let t=/ [^ \t]/g,i,r=0,s,o=0,a=0,l="";for(;i=t.exec(e);)a=i.index,a-r>n&&(s=o>r?o:a,l+=`
${e.slice(r,s)}`,r=s+1),o=a;return l+=`
`,e.length-r>n&&o>r?l+=`${e.slice(r,o)}
${e.slice(o+1)}`:l+=e.slice(r),l.slice(1)}function na(e,n){let t=/(\n+)([^\n]*)/g,i=e.indexOf(`
`);i===-1&&(i=e.length),t.lastIndex=i;let r=Vn(e.slice(0,i),n),s=e[0]===`
`||zt(e[0]),o,a;for(;a=t.exec(e);){let l=a[1],c=a[2];o=c!==""&&zt(c[0]),r+=l+(!s&&!o&&c!==""?`
`:"")+Vn(c,n),s=o}return r}var ia=/["\\\x00-\x1F\x7F-\xA0\u2028\u2029\uD800-\uDFFF\uFEFF\uFFFE\uFFFF]/gu;function ra(e){switch(e){case"\0":return"\\0";case"\x07":return"\\a";case"\b":return"\\b";case"	":return"\\t";case`
`:return"\\n";case"\v":return"\\v";case"\f":return"\\f";case"\r":return"\\r";case"\x1B":return"\\e";case'"':return'\\"';case"\\":return"\\\\";case"\x85":return"\\N";case"\xA0":return"\\_";case"\u2028":return"\\L";case"\u2029":return"\\P"}let n=e.charCodeAt(0),t=n.toString(16).toUpperCase();return n<=255?`\\x${"0".repeat(2-t.length)}${t}`:`\\u${"0".repeat(4-t.length)}${t}`}function sa(e){return e.replace(ia,ra)}var it=10,Jt={indent:2,seqNoIndent:!1,seqInlineFirst:!0,lineWidth:80,flowBracketPadding:!1,flowSkipCommaSpace:!1,flowSkipColonSpace:!1,quoteFlowKeys:!1,quoteStyle:"single",forceQuotes:!1,scalarStyleRules:Object.keys(Gn).map(e=>Reflect.get(Gn,e)),tagBeforeAnchor:!1};function oa(e){return e.tagged?e.tag:pi(e.tag)}function aa(e){let n={...Jt,...e};return n.flowSkipColonSpace&&(n.quoteFlowKeys=!0),{...n,defaultScalarTagName:n.schema.defaultScalarTag.tagName,openEnded:!1}}function qt(e,n){return`
${" ".repeat(e.indent*n)}`}function la(e,n,t,i,r,s){return{node:n,parent:t,level:i,isKey:r,flowOnly:s,shiftOfParent:i===0?-1:e.indent*(i-1),shiftOfContent:e.indent*Math.max(1,i),shiftOfFirstLine:r&&!s?e.indent*(i-1):i===0?0:e.indent*i,presenterOptions:e,allowedStylesMask:0,style:n.style}}function ca(e,n,t){let i="";for(let s=0,o=t.items.length;s<o;s+=1){let a=Z(e,n,t.items[s],t,{}).text;s>0&&(i+=`,${e.flowSkipCommaSpace?"":" "}`),i+=a}let r=e.flowBracketPadding&&t.items.length>0?" ":"";return`[${r}${i}${r}]`}function Zn(e,n,t,i){let r="";for(let s=0,o=t.items.length;s<o;s+=1){let a=Z(e,n+1,t.items[s],t,{block:!0,compact:e.seqInlineFirst,isblockseq:!0}).text;(!i||r!=="")&&(r+=qt(e,n)),a===""||it===a.charCodeAt(0)?r+="-":r+="- ",r+=a}return r}function da(e,n,t){let i="";for(let{key:s,value:o}of t.items){let a="";i!==""&&(a+=`,${e.flowSkipCommaSpace?"":" "}`);let l=Z(e,n,s,t,{iskey:!0}),c=l.text,u=Z(e,n,o,t,{}).text,p=e.flowSkipColonSpace||u===""?"":" ",f=s.kind==="scalar"&&l.noBody&&(s.tagged||s.anchor!==void 0),v=s.kind==="alias"||f?" ":"";a+=`${c}${v}:${p}${u}`,i+=a}let r=e.flowBracketPadding&&i!==""?" ":"";return`{${r}${i}${r}}`}function ua(e,n,t,i){let r="";for(let s=0,o=t.items.length;s<o;s+=1){let a="";(!i||r!=="")&&(a+=qt(e,n));let{key:l,value:c}=t.items[s],u=(l.kind==="mapping"||l.kind==="sequence")&&l.style===P.BLOCK&&l.items.length!==0||l.kind==="scalar"&&(l.style===g.LITERAL_BLOCK||l.style===g.FOLDED_BLOCK),p=u?Z(e,n+1,l,t,{block:!0,compact:!0,isblockseq:!Ht(e,l,n+1)}):Z(e,n+1,l,t,{block:!0,compact:!0,iskey:!0}),f=p.text,v=l.kind==="scalar"&&l.value.indexOf(`
`)!==-1,y=f.length>1024&&/^[\s\S]{1025}/u.test(f),w=u||v||y;w&&(f&&it===f.charCodeAt(0)?a+="?":a+="? "),a+=f,w&&(a+=qt(e,n));let S=Z(e,n+1,c,t,{block:!0,compact:w,isblockseq:w&&!Ht(e,c,n+1)}).text,z=l.kind==="scalar"&&p.noBody&&(l.tagged||l.anchor!==void 0),fe=!w&&(l.kind==="alias"||z)?" ":"";S===""||it===S.charCodeAt(0)?a+=`${fe}:`:a+=`${fe}: `,a+=S,r+=a}return r}function Ht(e,n,t){return n.kind==="alias"?!0:n.tagged||n.anchor!==void 0||e.indent<2&&t>0}function Z(e,n,t,i,r){if(t.kind==="alias")return e.openEnded=!1,{text:`*${t.anchor}`,noBody:!1};let{block:s=!1,iskey:o=!1,isblockseq:a=!1}=r,l=r.compact??!1,c=t.anchor!==void 0;Ht(e,t,n)&&(l=!1);let u,p=t.tagged,f=s&&(t.kind==="mapping"||t.kind==="sequence")&&t.style===P.BLOCK&&t.items.length!==0;if(t.kind==="mapping")f?u=ua(e,n,t,l):u=da(e,n,t);else if(t.kind==="sequence")f?e.seqNoIndent&&!a&&n>0?u=Zn(e,n-1,t,l):u=Zn(e,n,t,l):u=ca(e,n,t);else{let w=la(e,t,i,n,o,!s);Go(w);for(let S of e.scalarStyleRules)S(w);u=Vo(w),e.openEnded=(w.style===g.LITERAL_BLOCK||w.style===g.FOLDED_BLOCK)&&(t.value===`
`||t.value.endsWith(`

`)),p=t.tagged||u===""&&w.flowOnly&&i?.kind==="sequence"&&!c||w.style!==g.PLAIN&&t.tag!==e.defaultScalarTagName}(t.kind==="mapping"||t.kind==="sequence")&&!f&&(e.openEnded=!1),f&&l&&n>0&&e.indent>2&&(u=`${" ".repeat(e.indent-2)}${u}`);let v=u==="",y=u;if(p||c){let w=[],S=p?oa(t):null,z=c?`&${t.anchor}`:null;e.tagBeforeAnchor?(S!==null&&w.push(S),z!==null&&w.push(z)):(z!==null&&w.push(z),S!==null&&w.push(S));let fe=u===""||u.charCodeAt(0)===it?"":" ";y=`${w.join(" ")}${fe}${u}`}return{text:y,noBody:v}}function ha(e){return(e.kind==="sequence"||e.kind==="mapping")&&e.style===P.BLOCK&&e.items.length!==0&&!e.tagged&&e.anchor===void 0}function pa(e){let n="";for(let t of e.directives){if(t.kind==="yaml"){n+=`%YAML ${t.version}
`;continue}let{handle:i,prefix:r}=t;n+=`%TAG ${i} ${r}
`}return n}function fa(e,n){let t=aa(n),i="",r=!1;for(let s=0;s<e.length;s+=1){let o=e[s];t.openEnded=!1;let a=pa(o),l=a!=="",c=o.explicitStart||l||s>0&&!r;if(i+=a,o.contents===null)c&&(i+=`---
`);else if(c){let u=Z(t,0,o.contents,null,{block:!0,compact:!0}).text,p=u===""?"":l||ha(o.contents)?`
`:" ";i+=`---${p}${u}
`}else i+=Z(t,0,o.contents,null,{block:!0,compact:!0}).text+`
`;r=o.explicitEnd||t.openEnded,r&&(i+=`...
`)}return i}var ma={...Jt,schema:bs,skipInvalid:!1,noRefs:!1,flowLevel:-1,sortKeys:!1,transform:()=>{}};function ga(e,n){let t=String(e),i=String(n);return t<i?-1:t>i?1:0}function va(e,n){for(let t of e){let r=function(s){if(s.anchor!==void 0){let o=i.get(s.anchor);if(!o)return{kind:"alias",anchor:s.anchor};i.delete(s.anchor),s=o}if(s.kind==="sequence")for(let o=0;o<s.items.length;o++)s.items[o]=r(s.items[o]);else if(s.kind==="mapping")for(let o of s.items)o.key=r(o.key),o.value=r(o.value);return s},i=new Map;Ei([t],s=>{s.kind!=="alias"&&s.anchor!==void 0&&i.set(s.anchor,s),s.kind==="mapping"&&s.items.sort((o,a)=>n(o.key.kind==="scalar"?o.key.value:"",a.key.kind==="scalar"?a.key.value:""))}),i.size!==0&&t.contents&&(t.contents=r(t.contents))}}function qi(e,n={}){let t={...ma,...n},i=mo(e,t.schema,{noRefs:t.noRefs,skipInvalid:t.skipInvalid});return t.sortKeys&&va(i,t.sortKeys===!0?ga:t.sortKeys),t.flowLevel>=0&&Ei(i,(r,s)=>{if(!(s.depth<t.flowLevel))return(r.kind==="sequence"||r.kind==="mapping")&&(r.style=P.FLOW),Ti}),t.transform(i),fa(i,{...Ft(t,Object.keys(Jt)),schema:t.schema})}var Xa=A.DOCUMENT,el=A.SEQUENCE,tl=A.MAPPING,nl=A.SCALAR,il=A.ALIAS,rl=A.POP,sl=g.PLAIN,ol=g.SINGLE_QUOTED,al=g.DOUBLE_QUOTED,ll=g.LITERAL_BLOCK,cl=g.FOLDED_BLOCK,dl=P.BLOCK,ul=P.FLOW,hl=F.CLIP,pl=F.STRIP,fl=F.KEEP;var Hi=e=>structuredClone(e),Xt=(e,n)=>JSON.stringify(e)===JSON.stringify(n);function Ki(e){return e.length?qi(e).trimEnd():""}function Yi(e){if(!e.trim())return[];let n;try{n=Si(e)}catch(i){let r=i instanceof Error?i.message.split(`
`)[0]:"";throw new Error(`This is not valid YAML: ${r}`)}let t=Array.isArray(n)?n:[n];if(!t.every(i=>typeof i=="object"&&i!==null))throw new Error("Enter a list of Home Assistant actions.");return t}function Se(e){let n=e?.message??"Something went wrong.",t=/^([a-z_]+(?:\[\d+\]|\.[a-z_]+)*): (.*)$/s.exec(n);return t?{path:t[1].replace(/^(zones|passages|occupancy_rules)\[\d+\]\./,"").replace(/\[(\d+)\]/g,".$1"),message:t[2]}:{path:"",message:n}}var R=class{constructor(n){this.host=n;this.error=null;this.saving=!1;this.key=null;this.typed=new Map;this.invalid=new Map}load(n,t){this.key===n&&(this.dirty||Xt(this.original,t))||this.reset(n,t)}reset(n,t){this.key=n,this.original=t,this.value=Hi(t),this.error=null,this.typed.clear(),this.invalid.clear()}discard(){this.reset(this.key??"",this.original),this.host.requestUpdate()}get dirty(){return this.key!==null&&(this.invalid.size>0||!Xt(this.original,this.value))}get changes(){let[n,t]=[this.original,this.value],i=Object.entries(t).filter(([r,s])=>!Xt(n[r],s));return Object.fromEntries(i)}get(n){return n.split(".").reduce((t,i)=>t?.[i],this.value)}set(n,t){let i=n.split("."),r=i.pop(),s=i.reduce((o,a)=>o[a],this.value);s[r]=t,this.touch(n)}forget(n){for(let t of[this.typed,this.invalid])for(let i of t.keys())i.startsWith(n)&&t.delete(i)}type(n,t,i){this.typed.set(n,t);try{this.set(n,i(t)),this.invalid.delete(n)}catch(r){this.invalid.set(n,r.message),this.touch(n)}this.host.requestUpdate()}text(n,t){return this.typed.get(n)??t}problem(n){let t=this.invalid.get(n);return t||(this.error?.path===n?this.error.message:null)}async save(n){if(this.saving)return!1;if(this.invalid.size)return this.error={path:"",message:"Correct the marked fields first."},this.host.requestUpdate(),!1;let t=Hi(this.value);this.saving=!0,this.error=null,this.host.requestUpdate();try{return await n(),this.original=t,this.dirty||this.typed.clear(),!0}catch(i){return this.error=Se(i),!1}finally{this.saving=!1,this.host.requestUpdate()}}touch(n){(this.error?.path===n||this.error?.path==="")&&(this.error=null),this.host.requestUpdate()}};var J=q`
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
`;var en=[["overview","Overview"],["zones","Zones"],["camera","Camera"],["passages","Passages"],["occupancy","Occupancy"],["schedule","Schedule"],["history","History"],["settings","Settings"]],L=class extends U{constructor(){super(...arguments);this.busy=0}static{this.styles=[J]}static{this.properties={app:{attribute:!1}}}get form(){return null}get config(){return this.app.data.config}get working(){return this.busy>0}shouldUpdate(t){return!!this.app}render(){return d`<div class="stack">${this.content()}</div>`}async run(t,i,r){this.busy++,this.requestUpdate();try{let s=await this.app.call(t,i);return r&&this.app.notify(typeof r=="string"?r:r(s)),s}catch(s){this.app.notify(Se(s).message,!0);return}finally{this.busy--,this.requestUpdate()}}zoneName(t){return this.config.zones.find(i=>i.id===t)?.name??(t?"Deleted zone":"")}zonePicker(){let{zones:t}=this.config;return t.length?d`<div class="row" role="group" aria-label="Zone">
      ${t.map(i=>d`<button
            type="button"
            aria-pressed=${i.id===this.app.zone?.id?"true":"false"}
            @click=${()=>this.app.selectZone(i.id)}
          >
            ${i.name}
          </button>`)}
    </div>`:d`<div class="card">
        <p>There are no zones yet.</p>
        ${this.app.isAdmin?d`<div class="row">
              <button type="button" class="primary" @click=${()=>this.app.open("zones")}>Add a zone</button>
            </div>`:h}
      </div>`}viewOnly(){return this.app.isAdmin?h:d`<p class="note">Only administrators can change this.</p>`}};function T(e,n){customElements.get(e)||customElements.define(e,n)}function Ue(e,n){return Number(e.toFixed(n))}var ct=class{constructor(n){this.hass=n}get inches(){return this.hass.config.unit_system.accumulated_precipitation==="in"}get fahrenheit(){return this.hass.config.unit_system.temperature==="\xB0F"}label(n){return n==="length"?this.inches?"in":"mm":this.fahrenheit?"\xB0F":"\xB0C"}show(n,t){return t==="length"?this.inches?Ue(n/25.4,2):Ue(n,1):Ue(this.fahrenheit?n*1.8+32:n,1)}store(n,t){return t==="length"?this.inches?Ue(n*25.4,3):n:this.fahrenheit?Ue((n-32)/1.8,3):n}text(n,t){return`${this.show(n,t)} ${this.label(t)}`}time(n,t="\u2013"){if(!n)return t;let i=this.hass.locale?.time_format,r={weekday:"short",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit",timeZone:this.hass.config.time_zone};return(i==="12"||i==="24")&&(r.hour12=i==="12"),new Intl.DateTimeFormat(this.hass.locale?.language,r).format(new Date(n))}};var le={ATTRIBUTE:1,CHILD:2,PROPERTY:3,BOOLEAN_ATTRIBUTE:4,EVENT:5,ELEMENT:6},Wi=e=>(...n)=>({_$litDirective$:e,values:n}),dt=class{constructor(n){}get _$AU(){return this._$AM._$AU}_$AT(n,t,i){this._$Ct=n,this._$AM=t,this._$Ci=i}_$AS(n,t){return this.update(n,t)}update(n,t){return this.render(...t)}};var{I:El}=Ln;var ji=e=>e.strings===void 0;var ya={},Gi=(e,n=ya)=>e._$AH=n;var Vi=Wi(class extends dt{constructor(e){if(super(e),e.type!==le.PROPERTY&&e.type!==le.ATTRIBUTE&&e.type!==le.BOOLEAN_ATTRIBUTE)throw Error("The `live` directive is not allowed on child or event bindings");if(!ji(e))throw Error("`live` bindings can only contain a single expression")}render(e){return e}update(e,[n]){if(n===D||n===h)return n;let t=e.element,i=e.name;if(e.type===le.PROPERTY){if(n===t[i])return D}else if(e.type===le.BOOLEAN_ATTRIBUTE){if(!!n===t.hasAttribute(i))return D}else if(e.type===le.ATTRIBUTE&&t.getAttribute(i)===n+"")return D;return Gi(e),n}});var X=e=>`f-${e.replaceAll(".","-")}`;function Be(e,n,t,i,r){let s=e.problem(n);return d`<div class="field">
    <label for=${X(n)}>${t}</label>
    ${r} ${i?d`<small>${i}</small>`:h}
    ${s?d`<span class="wrong" role="alert">${s}</span>`:h}
  </div>`}var ze=(e,n)=>e.problem(n)?"true":"false",Te=e=>e.target.value;function M(e,n,t,i={}){let r=e.get(n)??"";return Be(e,n,t,i.help,d`<input
      id=${X(n)}
      type=${i.type??"text"}
      placeholder=${i.placeholder??""}
      aria-invalid=${ze(e,n)}
      .value=${r}
      @input=${s=>e.set(n,Te(s)||(i.optional?null:""))}
    />`)}function ee(e,n,t){return Be(e,n,t,void 0,d`<input
      id=${X(n)}
      type="time"
      aria-label=${t}
      aria-invalid=${ze(e,n)}
      .value=${(e.get(n)??"").slice(0,5)}
      @change=${i=>{Te(i)&&e.set(n,`${Te(i)}:00`)}}
    />`)}function _(e,n,t,i={}){let{quantity:r,factor:s=1}=i,o=e.get(n),a=p=>Number(p.toFixed(6)),l=p=>r?r.units.show(p,r.kind):a(p/s),c=r?r.units.label(r.kind):i.unit,u=p=>{if(!p.trim()&&i.optional)return null;let f=Number(p.replace(",","."));if(!p.trim()||!Number.isFinite(f))throw new Error("Enter a number.");return r?r.units.store(f,r.kind):a(f*s)};return Be(e,n,t,i.help,d`<div class="suffix">
      <input
        id=${X(n)}
        type="text"
        inputmode="decimal"
        placeholder=${i.placeholder??""}
        aria-invalid=${ze(e,n)}
        .value=${e.text(n,o==null?"":String(l(o)))}
        @input=${p=>e.type(n,Te(p),u)}
      />${c?d`<span>${c}</span>`:h}
    </div>`)}function C(e,n,t,i,r={}){let s=e.get(n)??"",o=i.some(([l])=>l===s),a=l=>{let c=Te(l)||null;e.set(n,c),r.onPick?.(c)};return Be(e,n,t,r.help,d`<select id=${X(n)} aria-invalid=${ze(e,n)} @change=${a}>
      ${r.optional!==void 0||!s?d`<option value="" .selected=${!s}>${r.optional??"Choose\u2026"}</option>`:h}
      ${s&&!o?d`<option value=${s} .selected=${!0}>${s} (not found)</option>`:h}
      ${i.map(([l,c])=>d`<option value=${l} .selected=${l===s}>${c}</option>`)}
    </select>`)}function tn(e,...n){return Object.values(e.states).filter(t=>!n.length||n.includes(t.entity_id.split(".")[0])).map(t=>{let i=t.attributes.friendly_name,r=t.entity_id;return[r,typeof i=="string"?`${i} (${r})`:r]}).sort((t,i)=>t[1].localeCompare(i[1]))}function B(e,n,t,i,r,s={}){return C(e,n,t,tn(i,...r),s)}function K(e,n,t,i){return d`<div class="field">
    <label class="check"
      ><input
        type="checkbox"
        .checked=${Vi(n)}
        @change=${r=>t(r.target.checked)}
      /><span>${e}</span></label
    >
    ${i?d`<small>${i}</small>`:h}
  </div>`}function ce(e,n,t,i){return K(t,!!e.get(n),r=>e.set(n,r),i)}function Ee(e,n,t,i,r={}){let s=e.get(n)??[],o=new Map(i),a=i.filter(([u])=>!s.includes(u)),l=(u,p)=>{let f=[...s];f.splice(p,0,...f.splice(u,1)),e.set(n,f)},c=e.problem(n);return d`<div class="field">
    <label for=${X(n)}>${t}</label>
    ${s.map((u,p)=>d`<div class="row">
        <span class="grow">${r.ordered?`${p+1}. `:""}${o.get(u)??`${u} (not found)`}</span>
        ${r.ordered?d`<button type="button" aria-label="Move up" ?disabled=${p===0} @click=${()=>l(p,p-1)}>↑</button>`:h}
        <button
          type="button"
          aria-label=${`Remove ${o.get(u)??u}`}
          @click=${()=>e.set(n,s.filter(f=>f!==u))}
        >
          Remove
        </button>
      </div>`)}
    <select
      id=${X(n)}
      aria-invalid=${c?"true":"false"}
      ?disabled=${!a.length}
      @change=${u=>{let p=u.target;p.value&&e.set(n,[...s,p.value]),p.value=""}}
    >
      <option value="">${a.length?"Add\u2026":r.empty??"Nothing to add"}</option>
      ${a.map(([u,p])=>d`<option value=${u}>${p}</option>`)}
    </select>
    ${r.help?d`<small>${r.help}</small>`:h}
    ${c?d`<span class="wrong" role="alert">${c}</span>`:h}
  </div>`}function ut(e,n,t){let i=e.get(n),r=e.problem(n),s=(o,a)=>e.set(n,a?[...i??[],o]:(i??[]).filter(l=>l!==o));return d`<fieldset class="field">
    <legend>Applies to</legend>
    ${K("Every zone",i===null,o=>e.set(n,o?null:[]))}
    ${i===null?h:t.map(o=>K(o.name,i.includes(o.id),a=>s(o.id,a)))}
    ${r?d`<span class="wrong" role="alert">${r}</span>`:h}
  </fieldset>`}function de(e,n,t,i){return Be(e,n,t,i,d`<textarea
      id=${X(n)}
      spellcheck="false"
      autocapitalize="off"
      aria-invalid=${ze(e,n)}
      .value=${e.text(n,Ki(e.get(n)??[]))}
      @input=${r=>e.type(n,Te(r),Yi)}
    ></textarea>`)}function W(e,n){if(!e.dirty&&!e.error)return h;let t=e.error,i=t?.path?`${t.path.replaceAll("."," \u203A ").replaceAll("_"," ")}: `:"";return d`<div class="savebar">
    <span role="status" class=${t?"wrong":""}
      >${t?`Not saved. ${i}${t.message}`:"Unsaved changes"}</span
    >
    <button type="button" ?disabled=${e.saving} @click=${()=>e.discard()}>Discard</button>
    <button type="button" class="primary" ?disabled=${e.saving} @click=${n}>
      ${e.saving?"Saving\u2026":"Save"}
    </button>
  </div>`}var nn=class extends U{constructor(){super(...arguments);this.path="";this.alt="";this.url="";this.failed=!1;this.large=!1}static{this.properties={path:{},alt:{},url:{state:!0},failed:{state:!0},large:{state:!0}}}static{this.styles=q`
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
  `}willUpdate(t){t.has("path")&&this.sign(this.path)}async sign(t){[this.url,this.failed]=["",!1];try{let i=await this.hass.callWS({type:"auth/sign_path",path:`/api/mowsense/${t}`,expires:3600});t===this.path&&(this.url=this.hass.hassUrl(i.path))}catch{t===this.path&&(this.failed=!0)}}render(){return this.failed?d`<p>This picture is not available any more.</p>`:d`<button
      type="button"
      class=${this.large?"large":""}
      aria-label=${`${this.alt}. ${this.large?"Show smaller":"Show larger"}`}
      @click=${()=>this.large=!this.large}
    >
      ${this.url?d`<img src=${this.url} alt=${this.alt} loading="lazy" @error=${()=>this.failed=!0} />`:h}
    </button>`}};T("mowsense-image",nn);var ue=(e,n,t)=>d`<mowsense-image .hass=${e} .path=${n} .alt=${t}></mowsense-image>`;var Zi={binary_sensor:{any_obstacle:{name:"Any obstacle",state:{on:"Obstacle",off:"Clear"}},obstacle_detected:{name:"Obstacle detected",state:{on:"Obstacle",off:"Clear"}},ready_to_mow:{name:"Ready to mow",state:{on:"Ready",off:"Not ready"}}},button:{force_mow_bypass_weather:{name:"Force mow: bypass weather and growth"},force_mow_bypass_all:{name:"Force mow: bypass all checks"},just_mow:{name:"Just mow"},mark_clean_reference:{name:"Mark clean reference"},reset_growth:{name:"Reset growth"}},image:{last_check:{name:"Last check"}},sensor:{status:{name:"Status",state:{ready:"Ready to mow",master_disabled:"MowSense is turned off",vacation_paused:"Paused for vacation",auto_mow_off:"Automatic mowing is off",start_action_missing:"No start action set",skipped_today:"Skipped today",stopped_by_person:"Stopped by a person today",obstacle_blocked_today:"Obstacle found today",vision_failed_today:"Obstacle check failed today",partial_mow_today:"Already partly mowed today",growth_below_target:"Grass is not long enough",min_interval:"Mowed too recently",outside_window:"Outside the mowing window",blockout:"Blockout or quiet hours",would_overrun_blockout:"Would run into a blockout",product_countdown:"Waiting after a lawn product",wet_lawn:"Lawn is too wet",raining:"Raining",rain_forecast:"Rain expected",frost:"Frost",weather_stale:"Weather data is missing or too old",occupied:"Lawn is occupied",occupancy_sensor_unavailable:"Occupancy sensor unavailable",session_active:"A mow is already active",mower_not_docked:"Mower is not docked",mower_unavailable:"Mower unavailable",battery_low:"Mower battery is low",battery_sensor_unavailable:"Battery sensor unavailable",vision_pending:"Waiting for the obstacle check",low_light:"Too dark for the obstacle check",passage_not_confirmed:"Passage not confirmed open"}},wetness_score:{name:"Wetness score"},predicted_growth_mm:{name:"Predicted growth"}},switch:{dry_run:{name:"Dry run"},vacation_pause:{name:"Vacation pause"},master_enable:{name:"Master enable"},auto_mow:{name:"Automatic mowing"}}};var Qi=Zi.sensor.status.state,_a={checking:"Checking for obstacles",opening:"Opening passages",starting:"Starting",mowing:"Mowing",returning:"Returning",closing:"Closing passages",paused:"Paused",recharging:"Recharging",waiting_docked:"Waiting in the dock",draining:"Going home",scheduled:"Scheduled",force_bypass_weather:"Forced, bypassing weather and growth",force_bypass_all:"Forced, bypassing all checks",just_mow:"Just Mow",alert_mow_started:"The mow is starting.",alert_start_rejected:"The mow was not started. See the status of the zone.",alert_expired:"This alert is too old for that.",alert_skipped:"Skipped for today.",alert_not_saved:"The picture could not be saved, so nothing was changed.",alert_clean_saved:"Saved as clean. This alert is too old to start a mow.",alert_clean_started:"Saved as clean. The mow is starting.",alert_clean_waiting:"Saved as clean. The mow waits for the other checks.",alert_used:"This alert was already used.",alert_unknown:"This alert no longer exists.",sent:"Sent",simulated:"Simulated, because dry run is on",refused:"Refused: a mow is active, or the mower may be in the passage",failed:"Failed",camera_failed:"The camera gave no picture",connection_failed:"The Ollama server could not be reached",image_unreadable:"The camera picture could not be read",invalid_answer:"The model gave no valid answer",not_configured:"No Ollama server and model are set up",timeout:"It took too long",clean:"Clean",obstacle:"Obstacle",false_positive:"False positive"};function k(e){if(!e)return"";let n=e.replaceAll("_"," ");return _a[e]??Qi[e]??n.charAt(0).toUpperCase()+n.slice(1)}var He=e=>Qi[e]??k(e),qe=e=>e.map(He).join(", "),he=e=>e===null?"":`${Math.round(e*100)}%`;function Ji(e){return e.accepted?`The mow is starting.${e.warnings.length?` Note: ${qe(e.warnings)}.`:""}`:`Not started: ${qe(e.blockers)}.`}var ht=e=>Array.isArray(e)?e.filter(n=>typeof n=="string"):[];function Xi(e){let{code:n,data:t,kind:i}=e,r=c=>typeof t[c]=="string"?t[c]:"",s=(...c)=>c.filter(Boolean).join(" \xB7 ");if(i==="evaluation"&&"start_type"in t){let c=qe(ht(t.blockers));return{title:n==="start_accepted"?"Start accepted":"Start rejected",detail:s(k(r("start_type")),c,`by ${r("origin")}`)}}if(i==="evaluation"){let c=ht(t.all);return c.length?{title:"Not ready",detail:qe(c)}:{title:"Ready to mow",detail:""}}if(i==="command")return{...{title:`Command: ${k(n).toLowerCase()}`},detail:s(k(r("result")).split(",")[0].split(":")[0],k(r("detail")))};if(i==="session")return{title:`Session: ${k(n).toLowerCase()}`,detail:k(r("reason"))};let o=typeof t.confidence=="number"?he(t.confidence):"",a=r("switch")&&`${k(r("switch"))} ${t.on?"on":"off"}`,l=r("reason")||r("error");return{title:k(n),detail:s(a,ht(t.objects).join(", "),o,l&&k(l),qe(ht(t.reasons)))}}var ba=[["dry_run","Dry run","Everything is checked and logged, but the mower and passages get no commands."],["master_enable","Master enable","Off stops every mow except Just Mow."],["vacation_pause","Vacation pause","Nothing is mowed until you turn this off, except with Just Mow."]],$a="This sends only the start action. MowSense checks nothing, and does not open a gate for the way out or the way home. Make sure that the lawn is clear and every passage stays open.",er="This skips the weather, growth and obstacle checks. Only the global switches, occupancy, the mower and the passages are checked. Look at the lawn first.",rn=class extends L{async start(n,t){let i=t==="just_mow"?{title:`Just Mow ${n.name}?`,text:$a,confirm:"Just Mow"}:t==="force_mow_bypass_all"?{title:`Mow ${n.name} without checks?`,text:er,confirm:"Mow"}:null;i&&!await this.app.ask(i)||await this.run("zone/action",{zone_id:n.id,action:t},Ji)}async useAlert(n,t){if(t==="mow_anyway"){let i=`Mow ${this.zoneName(n.zone_id)} anyway?`;if(!await this.app.ask({title:i,text:er,confirm:"Mow Anyway"}))return}await this.run("alert/action",{alert_id:n.id,action:t},i=>k(i.reply))}alertCard(n){let{snapshot:t}=n,i=t&&t.clear!==null,r=(s,o)=>d`<button type="button" ?disabled=${this.working} @click=${()=>this.useAlert(n,s)}>${o}</button>`;return d`<section class="card" data-alert=${n.id}>
      <h2>${n.simulated?"Simulated: ":""}${this.zoneName(n.zone_id)}: mow blocked</h2>
      <p>
        ${i?d`Possible obstacle: ${t.objects.join(", ")||"not named"}
              (${he(t.confidence)}). ${t.reasoning}`:"The obstacle check failed."}
      </p>
      <small>${this.app.units.time(n.created_at)}</small>
      ${t?ue(this.app.hass,`snapshot/${t.id}`,"The picture that was checked"):h}
      ${this.app.isAdmin?d`<div class="row">
              ${n.can_start?r("mow_anyway","Mow Anyway"):h}
              ${r("skip_today","Skip Today")}
              ${t?r("mark_clean","Mark as Clean"):h}
            </div>
            <small
              >${n.can_start?"Mark as Clean saves the picture and mows if every other check passes.":"This alert is too old to start a mow. Mark as Clean only saves the picture."}</small
            >`:h}
    </section>`}sessionCard(){let{session:n,mower_state:t}=this.app.overview;if(!n)return d`<section class="card">
        <h2>Mower</h2>
        <p>${t?k(t):"Unavailable"}. No mow is active.</p>
      </section>`;let i=n.start_type===null;return d`<section class="card">
      <h2>
        ${n.simulated?"Simulated mow":i?"Manual mow":"Mow"}${n.zone_id?`: ${this.zoneName(n.zone_id)}`:""}
      </h2>
      <dl>
        <dt>Phase</dt>
        <dd>${k(n.phase)}</dd>
        <dt>Mower</dt>
        <dd>${t?k(t):"Unavailable"}</dd>
        <dt>Started</dt>
        <dd>${this.app.units.time(n.started_at)}${i?"":`, ${k(n.start_type)}`}</dd>
      </dl>
      ${n.on_hold?d`<p class="note caution">Interrupted because the lawn was occupied.</p>
            ${this.app.isAdmin?d`<div class="row">
                  <button
                    type="button"
                    class="primary"
                    ?disabled=${this.working}
                    @click=${()=>this.run("session/resume",{},({blocker:r})=>r?`Not resumed: ${He(r)}.`:"The mow resumes.")}
                  >
                    Resume
                  </button>
                </div>`:h}`:h}
      ${i&&!n.zone_id?this.assign(n.id,"Which zone is being mowed?"):h}
    </section>`}assign(n,t){return d`<p>${t}</p>
      ${this.app.isAdmin?d`<div class="row">
            ${this.config.zones.map(i=>d`<button
                  type="button"
                  ?disabled=${this.working}
                  @click=${()=>this.run("zone/action",{zone_id:i.id,action:"assign_manual_mow",run_id:n},`Credited to ${i.name}.`)}
                >
                  ${i.name}
                </button>`)}
          </div>`:h}`}zoneCard(n,t){let{units:i,isAdmin:r}=this.app,s=t?.blockers[0],o=t?.blockers.slice(1)??[],a=t?t.simulated_growth_mm??t.growth_mm:0,l=t?.obstacle_check;return d`<section class="card" data-zone=${n.id}>
      <h2>${n.name}</h2>
      ${t?d`<p class="note ${s?"caution":"good"}">
              <strong>${s?He(s):"Ready to mow"}</strong>
              ${o.length?d`<br /><small>Also: ${o.map(He).join(", ")}</small>`:h}
            </p>
            <dl>
              <dt>Next mow</dt>
              <dd>${i.time(t.next_mow,"Not planned")}${t.next_mow?" (estimate)":""}</dd>
              <dt>Growth</dt>
              <dd>
                ${i.show(a,"length")} of ${i.text(t.growth_target_mm,"length")}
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
              <dd>${i.time(t.last_mow,"Not recorded")}</dd>
              <dt>Obstacles</dt>
              <dd>
                ${t.obstacle_check_enabled?l?`${l.obstacle===null?"Check failed":l.obstacle?l.objects.join(", ")||"Found":"Clear"}, ${i.time(l.checked_at)}`:"Not checked yet":"Not checked: no camera and area"}
              </dd>
              ${t.product_until?d`<dt>Don't mow until</dt>
                    <dd>${i.time(t.product_until)}</dd>`:h}
            </dl>
            ${Object.keys(t.weather_fallbacks).length?d`<small
                  >Local sensors without a value: ${Object.keys(t.weather_fallbacks).map(k).join(", ")}.
                  Weather data is used instead.</small
                >`:h}`:d`<p class="muted">Not evaluated yet.</p>`}
      ${r?this.controls(n,!!t?.skipped_today):h}
    </section>`}controls(n,t){let i=n.start_action.length>0,r=(s,o)=>d`<button type="button" ?disabled=${!i||this.working} @click=${()=>this.start(n,s)}>
        ${o}
      </button>`;return d`${K("Automatic mowing",n.auto_mow,s=>this.setSwitch("auto_mow",s,n.id),i?void 0:"Set a start action on the Zones page first. Mowing is not possible without one.")}
      <div class="row">
        ${r("force_mow_bypass_weather","Force mow: bypass weather and growth")}
        ${r("force_mow_bypass_all","Force mow: bypass all checks")} ${r("just_mow","Just Mow")}
        <button
          type="button"
          ?disabled=${t||this.working}
          @click=${()=>this.run("zone/action",{zone_id:n.id,action:"skip_today"},`${n.name} is skipped today.`)}
        >
          ${t?"Skipped today":"Skip today"}
        </button>
      </div>
      <small>Just Mow does not open a gate, not even for the way home.</small>`}async setSwitch(n,t,i){let r={switch:n,on:t,...i?{zone_id:i}:{}};await this.run("switch/set",r)}content(){let{overview:n,units:t,isAdmin:i}=this.app;return d`
      ${n.switches.dry_run?d`<p class="note caution" role="status">
            <strong>Dry run is on.</strong> MowSense simulates every mow. Your mower and passages get no
            commands.
          </p>`:h}
      ${n.alerts.map(r=>this.alertCard(r))}
      <div class="cards">
        ${this.sessionCard()}
        <section class="card">
          <h2>Switches</h2>
          <fieldset class="stack" ?disabled=${!i}>
            ${ba.map(([r,s,o])=>K(s,n.switches[r],a=>this.setSwitch(r,a),o))}
          </fieldset>
          ${this.viewOnly()}
        </section>
        ${n.unassigned_runs.map(r=>d`<section class="card">
              <h2>Which zone was mowed?</h2>
              ${this.assign(r.id,`The mower was started by hand and mowed for ${r.minutes} min, until ${t.time(r.ended_at)}.`)}
            </section>`)}
        ${this.config.zones.map(r=>this.zoneCard(r,n.zones[r.id]))}
      </div>
      ${this.config.zones.length?h:this.zonePicker()}
      <small>Obstacle detection is a convenience, not a safety device. Never rely on it to protect people, pets or property.</small>
    `}};T("mowsense-overview",rn);var pe=["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"];function pt(e){let[n=0,t=0]=e.split(":").map(Number);return n*60+t}var xe=e=>e.slice(0,5);function tr(e,n){let t=pe.map(()=>[]),i=(r,s,o,a,l)=>{let[c,u]=[pt(a),pt(l)];if(u>c){t[r].push({kind:s,label:o,from:c,to:u});return}t[r].push({kind:s,label:o,from:c,to:1440}),u>0&&t[(r+1)%7].push({kind:s,label:o,from:0,to:u})};pe.forEach((r,s)=>{let o=n.windows[s];if(o){let{start:l,latest_start:c}=o,u=`May start ${xe(l)}\u2013${xe(c)}`;t[s].push({kind:"window",label:u,from:pt(l),to:pt(c)})}let a=e.quiet_hours;if(a){let l=`Quiet hours ${xe(a.start)}\u2013${xe(a.end)}`;i(s,"quiet",l,a.start,a.end)}});for(let r of e.blockouts){if(r.zone_ids&&!r.zone_ids.includes(n.id))continue;let s=`${r.name} ${xe(r.start)}\u2013${xe(r.end)}`;for(let o of r.weekdays)i(o,"blockout",s,r.start,r.end)}return t}function ft(e){let{windows:n}=e.value,t=()=>e.set("windows",n.map(i=>i&&{...n.find(Boolean)??i}));return d`<div class="stack" data-windows>
    ${pe.map((i,r)=>{let s=`windows.${r}`,o=n[r]!==null;return d`<div class="row">
        <div class="grow">
          ${K(i,o,a=>e.set(s,a?{start:"10:00:00",latest_start:"15:00:00"}:null))}
        </div>
        ${o?d`<div class="grow">${ee(e,`${s}.start`,"Preferred start")}</div>
              <div class="grow">${ee(e,`${s}.latest_start`,"Latest start")}</div>`:d`<span class="grow muted">No mowing</span>`}
      </div>`})}
    ${n.filter(Boolean).length>1?d`<div class="row">
          <button type="button" @click=${t}>Use the first day's times for all days</button>
        </div>`:h}
  </div>`}var nr=[["kentucky_bluegrass","Kentucky bluegrass"],["perennial_ryegrass","Perennial ryegrass"],["tall_fescue","Tall fescue"],["fine_fescue","Fine fescue"],["cool_season_mix","Cool-season mix"],["bermuda","Bermuda / couch"],["zoysia","Zoysia"],["st_augustine","St. Augustine / buffalo"],["kikuyu","Kikuyu"],["centipede","Centipede"]],ka=[["full_sun","Full sun"],["part_shade","Part shade"],["shade","Shade"]],sn=class extends L{constructor(){super(...arguments);this.draft=new R(this);this.fresh=new R(this);this.adding=!1;this.days=new R(this)}get form(){return this.adding?this.fresh:this.draft}async add(){let{name:t,preset:i}=this.fresh.value,r={preset:i,...this.app.data.presets[i]},s="";await this.fresh.save(async()=>{s=(await this.app.call("zone/save",{changes:{name:t,turf:r}})).id})&&(this.adding=!1,await this.app.selectZone(s),this.app.notify(`${t} was added. Now set its start action.`))}async save(t){let{changes:i}=this.draft;await this.draft.save(()=>this.app.call("zone/save",{item_id:t.id,changes:i}))&&this.app.notify("Saved.")}async deleteItem(t){await this.app.ask({title:`Delete ${t.name}?`,text:"Its settings and mowing records are deleted, and so are occupancy rules and blockouts that apply only to this zone.",confirm:"Delete"})&&await this.run("zone/delete",{item_id:t.id},`${t.name} was deleted.`)}async move(t,i){let r=this.config.zones.map(o=>o.id),s=r.indexOf(t.id);r.splice(s+i,0,...r.splice(s,1)),await this.run("zone/reorder",{zone_ids:r})}addCard(){return d`<section class="card">
      <h2>Add a zone</h2>
      <div class="grid">
        ${M(this.fresh,"name","Name",{placeholder:"Front lawn"})}
        ${C(this.fresh,"preset","Grass type",nr)}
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
    </section>`}general(t){let i=this.app.overview.zones[t.id];return d`<section class="card">
      <h2>General</h2>
      <div class="grid">
        ${M(this.draft,"name","Name")}
        ${_(this.draft,"typical_duration_min","Typical duration",{unit:"min",help:"Time the mower needs for the whole zone. Set it accurately: a run below 70% of it counts as partial."})}
      </div>
      ${i?.measured_duration?d`<p class="muted">
            Measured from recent full mows: ${i.typical_duration_min} min, which is used instead. Entering a
            new value clears the measurements.
          </p>`:h}
      ${i&&i.partial_runs>=3?d`<p class="note caution" data-hint="partial">
            The last ${i.partial_runs} runs were all partial. Check whether the typical duration is too long.
          </p>`:h}
    </section>`}turf(){let{units:t,data:i}=this.app,{turf:r}=this.draft.value,s=r.growth_target_mm??r.target_cut_height_mm*i.growth_target_ratio,o=r.target_cut_height_mm*i.growth_warning_ratio,a={kind:"length",units:t},l={kind:"temperature",units:t},c=u=>{let p=i.presets[u??""];p&&(this.draft.forget("turf."),this.draft.set("turf",{...this.draft.value.turf,...p}))};return d`<section class="card">
      <h2>Turf</h2>
      <div class="grid">
        ${C(this.draft,"turf.preset","Grass type",[...nr,["custom","Custom"]],{onPick:c,help:"Fills in starting estimates, which you can change."})}
        ${_(this.draft,"turf.target_cut_height_mm","Target cut height",{quantity:a})}
        ${_(this.draft,"turf.growth_target_mm","Growth target",{quantity:a,optional:!0,placeholder:String(t.show(r.target_cut_height_mm*i.growth_target_ratio,"length")),help:"Mow after this much growth. Leave empty for 30% of the cut height."})}
        ${C(this.draft,"turf.exposure","Sun",ka)}
        ${ce(this.draft,"turf.irrigated","Irrigated","The soil never gets dry.")}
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
      ${ft(this.draft)}
    </section>`}action(t){return d`<section class="card">
      <h2>Start action</h2>
      ${t.start_action.length?h:d`<p class="note caution">
            Without a start action this zone cannot be mowed. MowSense does not guess one, because
            <code>lawn_mower.start_mowing</code> cannot choose a zone.
          </p>`}
      ${de(this.draft,"start_action","Home Assistant actions (YAML)",d`Must start the mower in this zone only. You can build it in an automation, choose “Edit in YAML” and
          copy the actions. Variables: <code>zone_id</code>, <code>zone_name</code>, <code>mower_entity_id</code>,
          <code>reason</code>.`)}
    </section>`}records(t){let i=this.app.overview.zones[t.id],{units:r}=this.app,s=i?.last_run,o=(a,l,c={})=>this.run("zone/action",{zone_id:t.id,action:a,...c},l);return d`<section class="card">
        <h2>Mowing record</h2>
        <dl>
          <dt>Last full mow</dt>
          <dd>${r.time(i?.last_mow??null,"Not recorded")}</dd>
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
          ${i?.product_until?`Not mowed until ${r.time(i.product_until)}.`:"Use this after you applied a product that needs time on the lawn."}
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
            ?disabled=${this.working||!i?.product_until}
            @click=${()=>o("clear_product","The countdown was cleared.")}
          >
            Clear
          </button>
        </div>
      </section>`}order(t){let{zones:i}=this.config,r=i.indexOf(t);return d`<div class="row">
      ${i.length>1?d`<button type="button" ?disabled=${r===0||this.working} @click=${()=>this.move(t,-1)}>Move up</button>
            <button type="button" ?disabled=${r===i.length-1||this.working} @click=${()=>this.move(t,1)}>
              Move down
            </button>
            <small class="grow">The order decides between zones that are equally due.</small>`:h}
      <button type="button" class="danger" ?disabled=${this.working} @click=${()=>this.deleteItem(t)}>Delete zone</button>
    </div>`}content(){let{zone:t,isAdmin:i}=this.app;this.fresh.load("new",{name:"",preset:"cool_season_mix"}),this.days.load("days",{days:3}),t&&this.draft.load(t.id,t);let r=this.config.passages.map(s=>[s.id,s.name]);return d`
      ${this.config.zones.length?this.zonePicker():h} ${this.viewOnly()}
      ${i?this.adding||!t?this.addCard():d`<div class="row">
              <button
                type="button"
                @click=${async()=>{if(this.draft.dirty)return this.app.notify("Save or discard your changes first.",!0);this.fresh.discard(),this.adding=!0,this.requestUpdate()}}
              >
                Add a zone
              </button>
            </div>`:h}
      ${t&&!this.adding?d`<fieldset class="stack" ?disabled=${!i}>
              ${this.general(t)} ${this.action(t)} ${this.turf()} ${this.schedule()}
              <section class="card">
                <h2>Route</h2>
                ${Ee(this.draft,"passage_ids","Passages between the dock and this zone",r,{ordered:!0,empty:"No other passages",help:"Opened before departure, in this order. Add passages on the Passages page."})}
              </section>
            </fieldset>
            ${i?d`${this.records(t)} ${this.order(t)}`:h}
            ${W(this.draft,()=>this.save(t))}`:h}
    `}};T("mowsense-zones",sn);function on(e,n){let t=i=>Number(Math.min(1,Math.max(0,i)).toFixed(4));return[t(e),t(n)]}function Aa(e,n,t,i){let[r,s,o,a,l,c]=[e[0]*i,e[1],n[0]*i,n[1],t[0]*i,t[1]],[u,p]=[l-o,c-a],f=u*u+p*p,v=f?Math.min(1,Math.max(0,((r-o)*u+(s-a)*p)/f)):0;return Math.hypot(r-o-v*u,s-a-v*p)}function ir(e,n,t){if(e.length<3)return[...e,n];let i=0,r=1/0;return e.forEach((s,o)=>{let a=Aa(n,s,e[(o+1)%e.length],t);a<r&&([i,r]=[o,a])}),[...e.slice(0,i+1),n,...e.slice(i+1)]}function mt(e,n,t){return(n[0]-e[0])*(t[1]-e[1])-(n[1]-e[1])*(t[0]-e[0])}function rr(e){let n=e.length;for(let t=0;t<n;t++)for(let i=t+2;i<n;i++){if(t===0&&i===n-1)continue;let[r,s]=[e[t],e[t+1]],[o,a]=[e[i],e[(i+1)%n]];if(mt(r,s,o)*mt(r,s,a)<0&&mt(o,a,r)*mt(o,a,s)<0)return!0}return!1}var sr=4,gt=.005,Sa={ArrowLeft:[-gt,0],ArrowRight:[gt,0],ArrowUp:[0,-gt],ArrowDown:[0,gt]},an=class extends L{constructor(){super(...arguments);this.draft=new R(this);this.frame=null;this.mask="";this.loading=!1;this.selected=-1;this.dragging=-1;this.undo=[];this.references=null;this.shownZone="";this.referencesAt=-1;this.test=null;this.stopTest=null}static{this.styles=[J,q`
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
    `]}get form(){return this.draft}disconnectedCallback(){super.disconnectedCallback(),this.stopTest?.()}willUpdate(t){let{zone:i,overview:r}=this.app;if(!i)return;i.id!==this.shownZone&&(this.shownZone=i.id,this.stopTest?.(),[this.frame,this.mask,this.references,this.test]=[null,"",null,null],[this.selected,this.undo,this.referencesAt]=[-1,[],-1]);let{camera_entity_id:s,polygon:o,vision:a}=i;this.draft.load(i.id,{camera_entity_id:s,polygon:o,vision:a});let l=r.zones[i.id]?.references??0;l!==this.referencesAt&&(this.referencesAt=l,this.loadReferences())}async loadReferences(){let t=this.shownZone,i=this.frame?{frame_size:[this.frame.width,this.frame.height]}:{},r=await this.run("references/list",{zone_id:t,...i});r&&t===this.shownZone&&(this.references=r),this.requestUpdate()}async loadFrame(t=[]){let{camera_entity_id:i}=this.draft.value;if(!i)return;let r=this.shownZone;this.loading=!0;let s=await this.run("polygon/preview",{camera_entity_id:i,polygon:t});this.loading=!1,!(!s||r!==this.shownZone||i!==this.draft.value.camera_entity_id)&&(t.length?this.mask=s.image:(this.frame=s,this.loadReferences()),this.requestUpdate())}async save(t){let{changes:i}=this.draft;await this.draft.save(()=>this.app.call("zone/save",{item_id:t.id,changes:i}))&&this.app.notify("Saved.")}change(t,i=!0){i&&this.undo.push(this.draft.value.polygon),this.mask="",this.draft.set("polygon",t)}pointAt(t){let i=this.renderRoot.querySelector(".drawing").getBoundingClientRect();return on((t.clientX-i.left)/i.width,(t.clientY-i.top)/i.height)}addPoint(t){let i=this.pointAt(t),r=ir(this.draft.value.polygon,i,this.frame.width/this.frame.height);this.change(r),this.selected=r.indexOf(i)}moveTo(t,i){this.change(this.draft.value.polygon.map((r,s)=>s===t?i:r),!1)}grab(t,i){t.target.setPointerCapture(t.pointerId),this.undo.push(this.draft.value.polygon),this.dragging=this.selected=i,this.requestUpdate()}nudge(t,i){if(t.key==="Delete")return this.removePoint(i);let r=Sa[t.key],s=this.draft.value.polygon[i];!r||!s||(t.preventDefault(),this.undo.push(this.draft.value.polygon),this.moveTo(i,on(s[0]+r[0],s[1]+r[1])))}removePoint(t){this.selected=-1,this.change(this.draft.value.polygon.filter((i,r)=>r!==t))}drawing(t){let{polygon:i}=this.draft.value,r=i.map(([o,a])=>`${o*t.width},${a*t.height}`).join(" "),s=rr(i);return d`
      <div class="drawing ${s?"crossing":""}">
        <img src=${t.image} alt="Current camera picture" />
        <svg
          viewBox="0 0 ${t.width} ${t.height}"
          preserveAspectRatio="none"
          role="presentation"
          @click=${o=>this.addPoint(o)}
        >
          ${Cn`<polygon points=${r}></polygon>`}
        </svg>
        ${i.map(([o,a],l)=>d`<button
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
        <button type="button" ?disabled=${!i.length} @click=${()=>this.change([])}>Clear</button>
        <button type="button" ?disabled=${i.length<3||s||this.loading} @click=${()=>this.loadFrame(i)}>
          Preview mask
        </button>
      </div>
      ${this.mask?d`<img class="preview" src=${this.mask} alt="Mask preview: everything outside the area is dark" />
            <small>This is what the model sees of the current picture.</small>`:h}
    `}area(){let{camera_entity_id:t,polygon:i}=this.draft.value,r=this.draft.problem("polygon");return d`<section class="card">
      <h2>Camera and area</h2>
      ${B(this.draft,"camera_entity_id","Camera",this.app.hass,["camera"],{optional:"No camera",help:"Zones without a camera and an area are mowed without an obstacle check."})}
      ${this.app.isAdmin?t?d`<div class="row">
                <button type="button" ?disabled=${this.loading} @click=${()=>this.loadFrame()}>
                  ${this.loading?"Loading\u2026":this.frame?"New picture":"Show picture and draw the area"}
                </button>
                <span class="muted">${i.length?`${i.length} points`:"No area is set yet"}</span>
              </div>
              ${this.frame?this.drawing(this.frame):h}`:h:d`<p>${i.length?`An area with ${i.length} points is set.`:"No area is set."}</p>`}
      ${r?d`<p class="wrong" role="alert">${r}</p>`:h}
    </section>`}settings(){return d`<section class="card">
      <h2>Obstacle check</h2>
      <div class="grid">
        ${C(this.draft,"vision.failure_policy","If a check fails",[["fail_closed","Do not mow today"],["fail_open","Mow anyway"]],{help:"For example if the camera or the Ollama server does not answer."})}
        ${_(this.draft,"vision.confidence_threshold","Confidence needed",{unit:"%",factor:.01,help:"A less certain \u201Cclear\u201D counts as an obstacle."})}
        ${_(this.draft,"vision.min_sun_elevation","Lowest sun",{unit:"\xB0 above the horizon"})}
        ${_(this.draft,"vision.min_brightness","Darkest picture",{unit:"of 255",help:"Mean brightness inside the area."})}
      </div>
    </section>`}async changeReferences(t,i,r){await this.run(`references/${t}`,{...i},r),await this.loadReferences()}referenceCard(t){let{isAdmin:i,units:r,hass:s}=this.app,o=this.references,a=t.camera_entity_id!==null&&t.polygon.length>0,l=async c=>{await this.app.ask({title:"Delete this reference?",text:"Checks will no longer compare the lawn with this picture.",confirm:"Delete"})&&await this.changeReferences("delete",{reference_id:c.id},"The reference was deleted.")};return d`<section class="card">
      <h2>Clean references</h2>
      <p class="muted">
        Pictures of the lawn without obstacles, which the model compares with the current one. Use 2 to
        ${sr}, in different light. Look at them closely: a picture with an obstacle can hide a real one.
      </p>
      ${o&&o.length<2?d`<p class="note caution" data-hint="references">
            ${o.length?"There is only 1 reference.":"There are no references."} Add at least 2 for reliable checks.
          </p>`:h}
      <div class="cards">
        ${(o??[]).map(c=>d`<div class="stack" data-reference=${c.id}>
              ${ue(s,`reference/${c.id}`,`Clean reference of ${r.time(c.at)}`)}
              <small>${r.time(c.at)}, ${c.width} × ${c.height}${c.pinned?", pinned":""}</small>
              ${c.mismatched?d`<p class="note bad" data-hint="mismatched">
                    Not used: its shape differs from the current camera picture. Delete it and add a new one.
                  </p>`:h}
              ${i?d`<div class="row">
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
      ${i?d`<div class="row">
              <button
                type="button"
                ?disabled=${!a||this.working}
                @click=${()=>this.changeReferences("capture",{zone_id:t.id},"The reference was saved.")}
              >
                Mark the lawn as clean now
              </button>
            </div>
            <small>
              ${a?`Takes a new picture and never starts a mow. With ${sr} references, it replaces the most similar one that is not pinned.`:"Save a camera and an area first."}
            </small>`:h}
    </section>`}async runTest(t){this.stopTest?.();let i=!0,r=null,s=()=>{i=!1,this.stopTest=null,r?.()};this.stopTest=s,this.test={state:"running"},this.requestUpdate();try{r=await this.app.hass.connection.subscribeMessage(o=>{i&&(this.test=o,this.requestUpdate(),(o.state==="done"||o.state==="error")&&s())},{type:"mowsense/vision/test",zone_id:t.id}),i||r()}catch(o){if(!i)return;let a=o.message??"The test could not be started.";this.test={state:"error",error:null,text:a},s(),this.requestUpdate()}}testCard(t){let{test:i}=this,r=t.camera_entity_id!==null&&t.polygon.length>0,s=i?.state==="queued"||i?.state==="running";return d`<section class="card">
      <h2>Test</h2>
      <div class="row">
        <button type="button" class="primary" ?disabled=${!r||s} @click=${()=>this.runTest(t)}>
          Test Vision Now
        </button>
        ${s?d`<button
              type="button"
              @click=${()=>{this.stopTest?.(),this.test=null,this.requestUpdate()}}
            >
              Cancel
            </button>`:h}
      </div>
      <small>
        ${r?"Checks the lawn with the saved settings. It never starts a mow and does not change the obstacle state.":"Save a camera and an area first."}
      </small>
      <div role="status" data-test=${i?.state??""}>
        ${i?i.state==="queued"?"Queued: another check is running.":i.state==="running"?"Running\u2026":i.state==="error"?d`<p class="note bad">${i.text}</p>`:d`<div class="stack">
                    <p class="note ${i.status==="clear"?"good":"caution"}">
                      <strong>${i.status==="obstacle"?"Not clear":k(i.status)}</strong>
                      ${i.confidence===null?"":` (${he(i.confidence)})`}${i.objects.length?`: ${i.objects.join(", ")}`:""}.
                      ${i.reasoning} ${i.error?k(i.error):""}
                    </p>
                    ${i.model?d`<small>${i.model}, ${((i.latency_ms??0)/1e3).toFixed(1)} s</small>`:h}
                    ${i.image?d`<img class="preview" src=${i.image} alt="The picture that was checked" />`:h}
                  </div>`:h}
      </div>
    </section>`}content(){let{zone:t,isAdmin:i}=this.app;return t?d`
      ${this.zonePicker()} ${this.viewOnly()}
      <p class="note caution">
        Obstacle detection is a convenience, not a safety device. Never rely on it to protect people, pets or property.
      </p>
      <fieldset class="stack" ?disabled=${!i}>${this.area()} ${this.settings()}</fieldset>
      ${this.referenceCard(t)} ${i?this.testCard(t):h}
      ${W(this.draft,()=>this.save(t))}
    `:this.zonePicker()}};T("mowsense-camera",an);var Ce=class extends L{constructor(){super(...arguments);this.draft=new R(this);this.chosen=null}get form(){return this.draft}async choose(t){if(this.draft.dirty){let i={title:"Discard changes?",text:"They are not saved.",confirm:"Discard"};if(!await this.app.ask(i))return}this.chosen=t,this.draft.reset(t,this.source(t)),this.requestUpdate()}source(t){return this.items().find(i=>i.id===t)??{id:"",...this.blank()}}async save(){let t=this.chosen==="",{id:i,...r}=this.draft.value,s=t?{changes:r}:{item_id:this.chosen,changes:this.draft.changes},o="";await this.draft.save(async()=>{o=(await this.app.call(`${this.command}/save`,s)).id})&&(t&&(this.chosen=o,this.draft.reset(o,{...this.draft.value,id:o})),this.app.notify("Saved."),this.requestUpdate())}async deleteItem(t){let i={title:`Delete ${t.name}?`,text:this.deleteText(t),confirm:"Delete"};if(!await this.app.ask(i))return;let r={item_id:t.id};await this.run(`${this.command}/delete`,r,`${t.name} was deleted.`)!==void 0&&(this.chosen=null),this.requestUpdate()}deleteText(t){return"This cannot be undone."}extra(t){return h}content(){let t=this.items(),i=t.find(a=>a.id===this.chosen);this.chosen===null&&t[0]&&(this.chosen=t[0].id);let r=this.chosen,s=i??t.find(a=>a.id===r);r!==null&&s&&this.draft.load(r,s);let o=r!==null&&(s||r===this.draft.value?.id);return d`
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
            ${W(this.draft,()=>this.save())}`:h}
    `}};var Ta=[["keep_open","Keep open"],["open_before_departure","Close, and open before departure"],["stay_closed","Stay closed"]],ln=class extends Ce{constructor(){super(...arguments);this.command="passage";this.noun="passage"}items(){return this.config.passages}blank(){return{name:"",cover_entity_id:"",contact_entity_id:null,contact_inverted:!1,mower_passed_entity_id:null,open_timeout_s:60,transit_close_delay_s:300,docked_close_delay_s:120,charging:"keep_open",pre_open_battery:80,open_when_unavailable:!1}}intro(){return d`<p class="muted">
      Gates and doors that MowSense opens for the mower. Choose the passages of each zone on the Zones page.
    </p>`}charging(t){let i=this.config.mowers[0]?.battery_entity_id;switch(t.charging){case"keep_open":return d`<p class="note" data-hint="charging">The passage may stand open for up to 3 hours while the mower charges.</p>`;case"open_before_departure":return d`<div class="grid">
            ${_(this.draft,"pre_open_battery","Open at battery level",{unit:"%"})}
          </div>
          <p class="note ${i?"":"caution"}" data-hint="charging">
            The level must be below the one at which your mower continues by itself, or the mower may meet a closed
            passage. From then on the passage stands open until the mower has left.
            ${i?"While the battery sensor is unavailable, the passage stays open.":d`<strong>This needs a battery sensor, which is not set. Until then the passage stays open.</strong>`}
          </p>`;default:return d`<p class="note bad" data-hint="charging">
          <strong>The mower may hit this passage.</strong> Many mowers leave the dock by themselves after charging, and
          MowSense may notice too late to open it.
        </p>`}}fields(t){let{hass:i}=this.app;return d`<section class="card">
        <h2>Passage</h2>
        <div class="grid">
          ${M(this.draft,"name","Name",{placeholder:"Side gate"})}
          ${B(this.draft,"cover_entity_id","Cover",i,["cover"])}
          ${B(this.draft,"contact_entity_id","Open contact",i,["binary_sensor"],{optional:"None: use the state of the cover",help:"A sensor that tells whether the passage is really open."})}
          ${t.contact_entity_id?ce(this.draft,"contact_inverted","Invert the contact","Turn this on if the sensor is \u201Con\u201D while the passage is closed."):h}
          ${B(this.draft,"mower_passed_entity_id","Mower-passed sensor",i,["binary_sensor"],{optional:"None: close after a delay"})}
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
        ${C(this.draft,"charging","Passage",Ta)} ${this.charging(t)}
      </section>
      <section class="card">
        <h2>If the mower is unavailable</h2>
        ${ce(this.draft,"open_when_unavailable","Open when the mower is unavailable")}
        <p class="note ${t.open_when_unavailable?"caution":""}" data-hint="unavailable">
          This suits enclosed mower tunnels. Do not use it for gates at the edge of your property or gates that keep pets
          in, because they could stand open unnoticed.
        </p>
      </section>`}extra(t){let i=r=>this.run("passage/test",{passage_id:t.id,open:r},({result:s})=>`${k(s)}.`);return d`<section class="card">
      <h2>Test</h2>
      <div class="row">
        <button type="button" ?disabled=${this.working} @click=${()=>i(!0)}>Open</button>
        <button type="button" ?disabled=${this.working} @click=${()=>i(!1)}>Close</button>
      </div>
      <small>
        ${this.app.overview.switches.dry_run?"Dry run is on, so the test is only simulated.":"Moves the real passage, with its saved settings. Not possible during a mow."}
      </small>
    </section>`}deleteText(t){let i=this.config.zones.filter(r=>r.passage_ids.includes(t.id));return i.length?`It is on the route of ${i.map(r=>r.name).join(", ")}. Remove it there first.`:"MowSense will no longer open or close it."}};T("mowsense-passages",ln);var cn=class extends Ce{constructor(){super(...arguments);this.command="occupancy";this.noun="rule"}items(){return this.config.occupancy_rules}blank(){return{name:"",sensor_entity_ids:[],zone_ids:null,action:"pause",go_to_action_id:null,on_clear:"auto_resume",clear_delay_min:10,max_pause_min:30}}intro(){return d`<p class="muted">
      A rule keeps the mower from starting while a sensor reports people, and interrupts a mow. A sensor that is
      unavailable counts as occupied. This is not a safety device.
    </p>`}fields(t){let i=(this.config.mowers[0]?.go_to_actions??[]).map(r=>[r.id??"",r.name]);return d`<section class="card">
        <h2>Rule</h2>
        ${M(this.draft,"name","Name",{placeholder:"People on the lawn"})}
        ${Ee(this.draft,"sensor_entity_ids","Sensors",tn(this.app.hass,"binary_sensor"),{empty:"No other sensors",help:"The rule is active while any of them is on."})}
        ${ut(this.draft,"zone_ids",this.config.zones)}
      </section>
      <section class="card">
        <h2>During a mow</h2>
        <div class="grid">
          ${C(this.draft,"action","The mower should",[["pause","Pause"],["dock","Go to the dock"],["go_to","Go somewhere else"]],{onPick:r=>{this.draft.set("go_to_action_id",r==="go_to"?i[0]?.[0]??null:null)}})}
          ${t.action==="go_to"?C(this.draft,"go_to_action_id","Where",i,{help:i.length?void 0:"Add a go-to action on the Settings page first."}):h}
          ${C(this.draft,"on_clear","When the lawn is clear again",[["auto_resume","Resume by itself"],["notify","Ask me with a notification"]],{help:"Resuming does not check for obstacles again."})}
          ${_(this.draft,"clear_delay_min","Must be clear for",{unit:"min"})}
          ${_(this.draft,"max_pause_min","Wait at most",{unit:"min",help:"Then the mower goes home and the zone is scheduled again."})}
        </div>
      </section>`}};T("mowsense-occupancy",cn);var Ea=[0,6,12,18,24],dn=class extends L{constructor(){super(...arguments);this.draft=new R(this)}static{this.styles=[J,q`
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
    `]}get form(){return this.draft}async save(t){let{windows:i,...r}=this.draft.changes;await this.draft.save(async()=>{i&&t&&await this.app.call("zone/save",{item_id:t.id,changes:{windows:i}}),Object.keys(r).length&&await this.app.call("config/update",{changes:r})})&&this.app.notify("Saved.")}week(t){let{windows:i,quiet_hours:r,blockouts:s}=this.draft.value,o=tr({...this.config,quiet_hours:r,blockouts:s},{...t,windows:i});return d`<section class="card">
      <h2>Week of ${t.name}</h2>
      <div class="week">
        ${pe.map((a,l)=>d`<span aria-hidden="true">${a.slice(0,3)}</span>
              <div class="track">
                ${o[l].map(c=>d`<div
                      class="bar ${c.kind}"
                      title=${c.label}
                      style="left: ${c.from/1440*100}%; width: ${(c.to-c.from)/1440*100}%"
                    ></div>`)}
                <span class="hidden">${a}: ${o[l].map(c=>c.label).join(", ")||"no mowing"}</span>
              </div>`)}
        <span></span>
        <div class="hours" aria-hidden="true">${Ea.map(a=>d`<span>${a}</span>`)}</div>
      </div>
      <div class="row muted">
        <span class="key"></span> May start <span class="key quiet"></span> Quiet hours
        <span class="key blockout"></span> Blockout
      </div>
      <small>A mow also waits if it would still be running when quiet hours or a blockout begin.</small>
    </section>`}blockout(t,i){let r=`blockouts.${i}`,s=this.draft.problem(`${r}.weekdays`),o=(a,l)=>this.draft.set(`${r}.weekdays`,(l?[...t.weekdays,a]:t.weekdays.filter(c=>c!==a)).sort());return d`<div class="card" data-blockout>
      <div class="grid">
        ${M(this.draft,`${r}.name`,"Name",{placeholder:"Garden party"})}
        ${ee(this.draft,`${r}.start`,"From")} ${ee(this.draft,`${r}.end`,"To")}
      </div>
      <fieldset class="field">
        <legend>Starts on</legend>
        <div class="row">
          ${pe.map((a,l)=>K(a.slice(0,3),t.weekdays.includes(l),c=>o(l,c)))}
        </div>
        ${s?d`<span class="wrong" role="alert">${s}</span>`:h}
      </fieldset>
      ${ut(this.draft,`${r}.zone_ids`,this.config.zones)}
      <div class="row">
        <button
          type="button"
          class="danger"
          @click=${()=>this.draft.set("blockouts",this.draft.value.blockouts.filter((a,l)=>l!==i))}
        >
          Remove
        </button>
      </div>
    </div>`}content(){let{zone:t,isAdmin:i}=this.app,{quiet_hours:r,blockouts:s}=this.config;this.draft.load(t?.id??"none",{windows:t?.windows??[],quiet_hours:r,blockouts:s});let o=this.draft.value;return d`
      ${this.zonePicker()} ${this.viewOnly()} ${t?this.week(t):h}
      <fieldset class="stack" ?disabled=${!i}>
        ${t?d`<section class="card">
              <h2>Mowing windows of ${t.name}</h2>
              ${ft(this.draft)}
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
      ${W(this.draft,()=>this.save(t))}
    `}};T("mowsense-schedule",dn);var xa=[["snapshots","Obstacle checks"],["log","Decision log"],["dataset","Dataset"]],un=class extends L{constructor(){super(...arguments);this.tab="snapshots";this.filter="";this.items=null;this.more=!1;this.totalBytes=0;this.request=0}firstUpdated(t){this.load()}async load(t=!1){let i=++this.request,r=t?this.items?.at(-1)?.id:void 0,{tab:s,filter:o}=this,a={...o?{zone_id:o}:{},...r?{before:r}:{}};t||(this.items=null);let l=await(s==="dataset"?this.run("dataset/list",{...a,limit:12}):this.run("history/list",{...a,kind:s,limit:s==="log"?50:12}));i===this.request&&(this.items=[...t?this.items??[]:[],...l?.items??[]],this.more=l?.more??!1,this.totalBytes=l?.total_bytes??0,this.requestUpdate())}show(t){this.tab=t,this.load()}async confirm(t){let i=await this.run("history/feedback",{snapshot_id:t.id},({category:r})=>`Saved to the dataset: ${k(r).toLowerCase()}.`);i&&(t.feedback=i.category),this.requestUpdate()}async useAlert(t,i){let r=t.alert;if(!r)return;let s=this.zoneName(t.zone_id);if(i==="mow_anyway"&&!await this.app.ask({title:`Mow ${s} anyway?`,text:"This skips the weather, growth and obstacle checks. Only the global switches, occupancy, the mower and the passages are checked.",confirm:"Mow Anyway"}))return;await this.run("alert/action",{alert_id:r.id,action:i},({reply:a})=>k(a))&&this.load()}snapshot(t){let{units:i,hass:r,isAdmin:s}=this.app,o=t.clear===null?"Check failed":t.clear?"Clear":"Possible obstacle",a=(l,c)=>d`<button type="button" ?disabled=${this.working} @click=${c}>${l}</button>`;return d`<section class="card" data-snapshot=${t.id}>
      <h3>${this.zoneName(t.zone_id)}: ${o}</h3>
      ${ue(r,`snapshot/${t.id}`,`Obstacle check of ${i.time(t.at)}`)}
      <p>
        ${t.objects.length?`${t.objects.join(", ")}. `:""}${t.reasoning}
        ${t.confidence===null?"":`(${he(t.confidence)})`}
      </p>
      <small>${i.time(t.at)}${t.model?`, ${t.model}`:""}</small>
      ${t.feedback?d`<small>Saved to the dataset as: ${k(t.feedback).toLowerCase()}</small>`:h}
      ${s?d`<div class="row">
            ${t.clear!==null&&!t.feedback?a(t.clear?"Correct, clear":"Correct, obstacle",()=>this.confirm(t)):h}
            ${t.alert?d`${t.feedback?h:a("Mark as Clean",()=>this.useAlert(t,"mark_clean"))}
                ${t.alert.can_start?a("Mow Anyway",()=>this.useAlert(t,"mow_anyway")):h}`:h}
          </div>`:h}
    </section>`}entry(t){let{title:i,detail:r}=Xi(t);return d`<div>
      <strong>${i}</strong> ${t.simulated?d`<small>(simulated)</small>`:h}
      <div>${r}</div>
      <small>${this.app.units.time(t.at)}${t.zone_id?` \xB7 ${this.zoneName(t.zone_id)}`:""}</small>
    </div>`}datasetCard(t){let{units:i,hass:r,isAdmin:s}=this.app,o=async()=>{await this.app.ask({title:"Delete this item?",text:"Both pictures and their record are deleted.",confirm:"Delete"})&&(await this.run("dataset/delete",{item_id:t.id},"The item was deleted."),await this.load())};return d`<section class="card" data-item=${t.id}>
      <h3>${this.zoneName(t.zone_id)}: ${k(t.category).toLowerCase()}</h3>
      ${ue(r,`dataset/${t.id}`,`Dataset item of ${i.time(t.at)}`)}
      <small>${i.time(t.at)}</small>
      ${s?d`<div class="row">
            <button type="button" class="danger" ?disabled=${this.working} @click=${o}>Delete</button>
          </div>`:h}
    </section>`}list(){let{items:t,tab:i}=this;return t?t.length?i==="log"?d`<section class="card">${t.map(r=>this.entry(r))}</section>`:d`<div class="cards">
      ${i==="snapshots"?t.map(r=>this.snapshot(r)):t.map(r=>this.datasetCard(r))}
    </div>`:d`<p class="muted">Nothing here yet.</p>`:d`<p class="muted" role="status">Loading…</p>`}content(){let{retention:t,zones:i}=this.config;return d`
      <div class="row" role="tablist">
        ${xa.map(([r,s])=>d`<button type="button" role="tab" aria-selected=${r===this.tab?"true":"false"} @click=${()=>this.show(r)}>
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
            ${i.map(r=>d`<option value=${r.id}>${r.name}</option>`)}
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
    `}};T("mowsense-history",un);var Ca=[["temperature","Temperature","sensor"],["humidity","Humidity","sensor"],["wind","Wind speed","sensor"],["solar","Solar radiation","sensor"],["rainfall","Rainfall","sensor"],["rain_state","Raining","binary_sensor"]],Na=[["vision_problem","Obstacle or failed check"],["mower_passage_problem","Mower or passage problem (urgent)"],["which_zone","Which zone was mowed?"],["started_finished","Started and finished"],["delayed_skipped","Delayed or skipped"],["sensor_problem","A sensor problem blocks mowing"]],hn=class extends L{constructor(){super(...arguments);this.draft=new R(this);this.models=null;this.modelError=""}get form(){return this.draft}async save(){let{changes:t}=this.draft;await this.draft.save(()=>this.app.call("config/update",{changes:t}))&&this.app.notify("Saved.")}async findModels(){let{url:t}=this.draft.value.ollama,i=await this.run("ollama/models",t?{url:t}:{});i&&(this.models=i.models,this.modelError=i.error?`${k(i.error)}.`:i.models.length?"":"The server has no models.",this.requestUpdate())}mower(){let{hass:t}=this.app,{mower:i}=this.draft.value;return d`<section class="card">
      <h2>Mower</h2>
      <div class="grid">
        ${B(this.draft,"mower.entity_id","Mower",t,["lawn_mower"])}
        ${B(this.draft,"mower.battery_entity_id","Battery sensor",t,["sensor"],{optional:"None",help:"With one, a scheduled mow needs 80% charge."})}
        ${_(this.draft,"mower.recharge_threshold","Recharge threshold",{unit:"%",help:"A mower that goes home with less battery than this is recharging."})}
        ${_(this.draft,"mower.start_confirm_timeout_s","Must report mowing within",{unit:"s",help:"Increase this if your mower leaves the dock slowly or waits for a position fix."})}
      </div>
      <p class="note ${i.battery_entity_id?"":"caution"}" data-hint="manual-dock">
        Telling a manual dock from a recharge needs a battery sensor. Without one, every early return to the dock counts
        as a recharge.
      </p>
      <details>
        <summary>Current zone, for mows that were started by hand</summary>
        <div class="grid">
          ${i.current_zone_template?h:B(this.draft,"mower.current_zone_entity_id","Sensor with the current zone",t,[],{optional:"None"})}
          ${i.current_zone_entity_id?h:M(this.draft,"mower.current_zone_template","Or a template",{optional:!0,help:"Must give the name or ID of a zone."})}
        </div>
      </details>
      <details>
        <summary>Custom dock, pause and resume actions</summary>
        <div class="stack">
          ${de(this.draft,"mower.dock_action","Dock (YAML)","Empty: lawn_mower.dock")}
          ${de(this.draft,"mower.pause_action","Pause (YAML)","Empty: lawn_mower.pause")}
          ${de(this.draft,"mower.resume_action","Resume (YAML)","Empty: lawn_mower.start_mowing")}
        </div>
      </details>
      <details>
        <summary>Go-to actions, for occupancy rules</summary>
        <div class="stack">
          ${i.go_to_actions.map((r,s)=>d`<div class="stack">
                ${M(this.draft,`mower.go_to_actions.${s}.name`,"Name",{placeholder:"Behind the shed"})}
                ${de(this.draft,`mower.go_to_actions.${s}.action`,"Actions (YAML)")}
                <div class="row">
                  <button
                    type="button"
                    class="danger"
                    @click=${()=>{this.draft.forget("mower.go_to_actions."),this.draft.set("mower.go_to_actions",i.go_to_actions.filter((o,a)=>a!==s))}}
                  >
                    Remove
                  </button>
                </div>
              </div>`)}
          <div class="row">
            <button
              type="button"
              @click=${()=>this.draft.set("mower.go_to_actions",[...i.go_to_actions,{name:"",action:[]}])}
            >
              Add a go-to action
            </button>
          </div>
        </div>
      </details>
    </section>`}weather(){let{hass:t,units:i}=this.app,{weather:r}=this.draft.value;return d`<section class="card">
      <h2>Weather</h2>
      <div class="grid">
        ${C(this.draft,"weather.source","Source",[["ha_entity","Home Assistant weather entity"],["open_meteo","Open-Meteo (online service)"]])}
        ${r.source==="ha_entity"?B(this.draft,"weather.entity_id","Weather entity",t,["weather"],{help:"Must have an hourly forecast."}):h}
      </div>
      ${r.source==="open_meteo"?d`<p class="note" data-hint="open-meteo">
            Open-Meteo is run by a third party. MowSense sends it your home coordinates, rounded to two decimals.
          </p>`:h}
      <h3>Do not mow when</h3>
      <div class="grid">
        ${_(this.draft,"weather.wetness_limit","Wetness is at least",{unit:"of 100"})}
        ${_(this.draft,"weather.rain_probability_limit","Chance of rain is at least",{unit:"%",help:"Within 3 hours."})}
        ${_(this.draft,"weather.rain_amount_limit_mm","Expected rain is at least",{quantity:{kind:"length",units:i},help:"Within 3 hours."})}
        ${_(this.draft,"weather.frost_limit_c","Temperature is at most",{quantity:{kind:"temperature",units:i},help:"Now or in the past 3 hours."})}
      </div>
      <details>
        <summary>Local sensors</summary>
        <div class="grid">
          ${Ca.map(([s,o,a])=>B(this.draft,`weather.overrides.${s}`,o,t,[a],{optional:"Use the weather source"}))}
          ${r.overrides.rainfall?C(this.draft,"weather.overrides.rainfall_kind","Rainfall sensor shows",[["last_24h","Rain in the last 24 hours"],["growing_total","A total that keeps growing"]],{help:"Not used if the sensor shows a rate, such as mm/h."}):h}
        </div>
      </details>
    </section>`}ollama(){let{model:t}=this.draft.value.ollama,i=(this.models??[]).filter(r=>r.vision!==!1).map(r=>[r.name,r.vision?r.name:`${r.name} (may not support pictures)`]);return d`<section class="card">
      <h2>Ollama</h2>
      <p class="muted">The local server that looks for obstacles. Choose a model that can read pictures.</p>
      <div class="grid">
        ${M(this.draft,"ollama.url","Address",{type:"url",optional:!0,placeholder:"http://ollama.local:11434"})}
        ${this.models?C(this.draft,"ollama.model","Model",i,{optional:"None"}):d`<div class="field"><label>Model</label><span>${t??"None"}</span></div>`}
      </div>
      ${this.app.isAdmin?d`<div class="row">
            <button type="button" ?disabled=${this.working} @click=${()=>this.findModels()}>Find models</button>
            ${this.modelError?d`<span class="wrong" role="alert">${this.modelError}</span>`:h}
          </div>`:h}
    </section>`}notifications(){let t=Object.keys(this.app.hass.services.notify??{}).filter(i=>i.startsWith("mobile_app_")).map(i=>[`notify.${i}`,i.slice(11).replaceAll("_"," ")]);return d`<section class="card">
      <h2>Notifications</h2>
      <div class="cards">
        ${Na.map(([i,r])=>d`<fieldset class="stack">
              <legend>${r}</legend>
              ${ce(this.draft,`notifications.${i}.persistent`,"In Home Assistant")}
              ${Ee(this.draft,`notifications.${i}.mobile_services`,"On phones",t,{empty:"No other phones"})}
            </fieldset>`)}
      </div>
    </section>`}content(){let{weather:t,ollama:i,notifications:r,retention:s,mowers:o}=this.config,{id:a,...l}=o[0];return this.draft.load("settings",{mower:l,weather:t,ollama:i,notifications:r,retention:s}),d`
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
      ${W(this.draft,()=>this.save())}
    `}};T("mowsense-settings",hn);var Oa=7e3;function La(e,n){switch(e){case"overview":return d`<mowsense-overview .app=${n}></mowsense-overview>`;case"zones":return d`<mowsense-zones .app=${n}></mowsense-zones>`;case"camera":return d`<mowsense-camera .app=${n}></mowsense-camera>`;case"passages":return d`<mowsense-passages .app=${n}></mowsense-passages>`;case"occupancy":return d`<mowsense-occupancy .app=${n}></mowsense-occupancy>`;case"schedule":return d`<mowsense-schedule .app=${n}></mowsense-schedule>`;case"history":return d`<mowsense-history .app=${n}></mowsense-history>`;case"settings":return d`<mowsense-settings .app=${n}></mowsense-settings>`}}var pn=class extends U{constructor(){super(...arguments);this.narrow=!1;this.running=!0;this.current="overview";this.zoneId="";this.notice=null;this.question=null;this.problem="";this.noticeTimer=0;this.subscription=null;this.look=""}static{this.properties={hass:{attribute:!1,hasChanged:()=>!1},narrow:{type:Boolean},route:{attribute:!1},data:{state:!0},overview:{state:!0},current:{state:!0},zoneId:{state:!0},notice:{state:!0},question:{state:!0},problem:{state:!0}}}static{this.styles=[J,q`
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
    `]}get hass(){return this.connected}set hass(t){let i=!this.connected;this.connected=t;let r=JSON.stringify([t.themes?.darkMode,t.locale,t.config.unit_system,t.config.time_zone,t.user?.is_admin]);r!==this.look&&(this.look=r,this.toggleAttribute("dark",!!t.themes?.darkMode),this.requestUpdate()),i&&this.isConnected&&this.connect()}connectedCallback(){super.connectedCallback(),this.connected&&this.connect()}disconnectedCallback(){super.disconnectedCallback();let t=this.subscription;this.subscription=null,t?.then(i=>i()).catch(()=>{})}connect(){this.subscription||(this.refresh(),this.subscription=this.connected.connection.subscribeMessage(t=>{t.config_changed&&this.refresh(),t.overview!==void 0&&(this.running=t.overview!==null,t.overview&&(this.overview=t.overview),this.requestUpdate())},{type:"mowsense/subscribe"}),this.subscription.catch(t=>this.problem=Se(t).message))}async refresh(){try{this.data=await this.call("config/get"),this.problem=""}catch(t){this.problem=Se(t).message}}call(t,i={}){return this.connected.callWS({type:`mowsense/${t}`,...i})}notify(t,i=!1){window.clearTimeout(this.noticeTimer),this.notice={text:t,bad:i},this.noticeTimer=window.setTimeout(()=>this.notice=null,Oa)}ask(t){return this.question?.answer(!1),new Promise(i=>this.question={...t,answer:i})}answer(t){this.question?.answer(t),this.question=null}async mayLeave(){let t=this.renderRoot.querySelector("main > *");if(!t?.form?.dirty)return!0;let i=await this.ask({title:"Discard changes?",text:"This page has changes that are not saved.",confirm:"Discard"});return i&&t.form.discard(),i}async open(t){if(t===this.current||!await this.mayLeave())return;this.current=t;let i=`${this.route?.prefix??"/mowsense"}/${t}`;window.history.pushState(null,"",i),window.dispatchEvent(new CustomEvent("location-changed",{detail:{replace:!1}})),window.scrollTo(0,0)}async selectZone(t){return t!==this.zoneId&&!await this.mayLeave()?!1:(this.zoneId=t,!0)}willUpdate(t){if(t.has("route")){let i=this.route?.path.split("/")[1]||"overview";this.current=en.find(([r])=>r===i)?.[0]??"overview"}}updated(t){let i=this.renderRoot.querySelector("dialog");this.question&&i&&!i.open&&i.showModal(),t.has("current")&&this.renderRoot.querySelector('nav [aria-current="page"]')?.scrollIntoView({block:"nearest",inline:"nearest"})}body(){let{connected:t,data:i,overview:r}=this;if(this.problem&&!i)return d`<p class="note bad" role="alert">${this.problem}</p>`;if(!t||!i||!r)return d`<p class="muted" role="status">Loading…</p>`;let s=i.config.zones,o={hass:t,units:new ct(t),data:i,overview:r,isAdmin:t.user?.is_admin??!1,zone:s.find(a=>a.id===this.zoneId)??s[0],call:(a,l)=>this.call(a,l),notify:(a,l)=>this.notify(a,l),ask:a=>this.ask(a),open:a=>{this.open(a)},selectZone:a=>this.selectZone(a)};return La(this.current,o)}render(){let{question:t,notice:i}=this;return d`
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
          ${en.map(([r,s])=>d`<button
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
      ${i?d`<div class="toast ${i.bad?"bad":""}" role=${i.bad?"alert":"status"}>
            <span>${i.text}</span>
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
    `}};T("mowsense-panel",pn);export{pn as MowSensePanel};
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
