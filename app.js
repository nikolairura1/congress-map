"use strict";
const $=id=>document.getElementById(id);
const map=L.map("map",{minZoom:2}).setView([38,-96],4);
map.attributionControl.setPrefix(false);
const layer=L.geoJSON(null).addTo(map);
const base="data/";
const names="Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming|District of Columbia|Puerto Rico|Guam|American Samoa|Virgin Islands|Northern Mariana Islands".split("|");
const codes="AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR GU AS VI MP".split(" ");
const states=new Map(names.map((n,i)=>[n.toLowerCase(),codes[i]]));
const stateCode=s=>states.get(String(s).toLowerCase())||String(s).toUpperCase();
const colors={Democrat:"#577aa8",Republican:"#b65b53",Whig:"#c1a057",Federalist:"#8276a6","Democratic-Republican":"#73966c",Independent:"#9c8b65"};
let chamber="rep",members=[],generation=0,cache=new Map(),active=[],selected=null,historicalOpenings={},senateReference={};
const today=()=>new Date().toISOString().slice(0,10);
const beginning=c=>c===73?"1933-03-04":c>=74?(1935+2*(c-74))+"-01-03":(1789+2*(c-1))+"-03-04";
function congress(d){let c=1;while(c<200&&beginning(c+1)<=d)c++;return c;}
function party(t,d){const changes=(t.party_affiliations||[]).filter(a=>a.start<=d).sort((a,b)=>b.start.localeCompare(a.start));return canonicalParty(changes[0]?.party||t.party||"Unknown",d);}
const partyMonograms={"Democrat":"D","Republican":"R","Independent":"I","Whig":"W","Federalist":"F","Democratic-Republican":"DR","Progressive":"P","American":"A","Free Soil":"FS","Populist":"Pop","National Republican":"NR","Anti-Jacksonian":"AJ","Liberty":"L","Readjuster":"Re","Conservative":"C","Farmer-Labor":"FL","Unknown":"?"};
function partyMonogram(p){return partyMonograms[p]||String(p||"?").split(/[\s-]+/).map(w=>w[0]||"").join("").slice(0,3).toUpperCase();}
// Traditional party mascots, drawn as locally embedded vector silhouettes.
const partyAnimals={
 Democrat:"M3 12L7 10L11 11L14 8L17 3L19 3L20 9L22 2L24 3L24 10L29 12L28 16L23 17L21 15L19 20L20 29L16 29L14 22L10 22L9 29L5 29L6 19L4 16L2 19L0 18Z",
 Republican:"M2 15Q2 7 9 6Q17 3 23 8Q28 8 29 14L29 22Q29 28 25 28Q22 28 22 25L24 24Q26 26 26 22V17L23 16L22 26H18L17 20H11L10 26H6V17L4 19L2 23L1 22L3 16Z"
};
function animalSVG(p){
 const path=partyAnimals[p];if(!path)return "";
 return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 30 32" width="30" height="32" aria-hidden="true"><path fill="'+(colors[p]||"#988767")+'" d="'+path+'"/><path fill="white" d="M9 10l1 2 2 .3-1.5 1.5.4 2-1.9-1-1.9 1 .4-2L6 12.3l2-.3z M16 10l1 2 2 .3-1.5 1.5.4 2-1.9-1-1.9 1 .4-2-1.5-1.5 2-.3z"/></svg>';
}
const suppliedPartyLogos={"Populist":"iVBORw0KGgoAAAANSUhEUgAAACgAAAAjBAMAAAAUF1WdAAAAJFBMVEUAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACmWAJHAAAADHRSTlMCMFD0bdCxkAAAAACpc4gUAAAB40lEQVR42n2STWsTURSGn3vvFE1smjtTRSLq3BmzaWs/jEpXYshWRPEnCN36R9z0F0h/gYjdKhbEoqgxoIWKtJl+INaG6TRamUo610USaVV8N+e857znY/FCH1VMP5XdIKqgb+P2WK9phDVg5gBwAAia69qKtSTqKhQAbZ2DfdnZykzSG5dDSYBAZj7vW32lzef2c0hTFI2JJO0f0lJLc5mDh7Q7MgYBwkpfmaCOU1i1qhN1r4d2V1eeQsdk662kt3NntyR/pEDreDzm95SeBtMAMniLaxPHdSFUkysAhO7qlUK9KcId/gGv9ldJidHSdFsnQVKeiiB0r3/UqRKnF1R+ZKt0zC2dvfYhvJiN+ssS4Sn75M6mFvMG5KtHkUEigoLV7W3hj0fQqdqNRST29UIWDZZ9FT9LVDYn8+eQnAd59XFhodMUG7fk9MDwZvcF10UDwtNeQKgBZC34408JA9+86m/uIjQO2BOLowOTby5ofzdhqjB/c1YCU5h7RW3i4Wa1+ODFyVkUqLT0bu/z9M/y8tLX1XT/xksk2IlPe1llk5UKQNIABTL+MrxdH187w5IT48Qp/4UIAc1h2yBmiiPLM2ND0WErnhp0n9e8YnjEn9oe7Hy/H+0dWelonEuIu132C2QhnXmMrLRcAAAAAElFTkSuQmCC","Farmer-Labor":"iVBORw0KGgoAAAANSUhEUgAAACgAAAAoBAMAAAB+0KVeAAAAJFBMVEUNDQ0AAACfn59gYGDl5eX4+PhaWlokJCQgICCfn59eXl6goKDkXOueAAAADHRSTlP9AP/8/xJmqGJkrCFs7BwYAAACPElEQVR42j2TPWgVQRSFv7nzNG7U7MwLKEIw+0wVRNgYG0HQgIVgYyEphQip4g9iYSUGrGzE2som1mpt8UCx8YeNoKaQZJIoCeh7O++p+JedsVi1PId7z70czlEWAL5fvsW1r/droBOAwSuPvyWtldXpIQegLDA4+8ioFZcp1k+3/03++tRPHdkPuy88SwABBvrGYK0yJWl2BmgAc/di9wWAxhxY2Ak6YWDjB28BiOV4+9jRJQTmShvIOQLQzvpvQOAGaSF+sgsnCWZx8B5C2Uo7hLGXrZyQszi1fhbhZuwViKMsoKBy6QTK9Cc6jsOBYtK7Chon3k/IjonSodWwHit3MwYxjhmJKVB5X0SKPMupVqORn9ICbXyO0jF6MHJXrlJB5WMlaeYBCg5KiQOiwSya2k0aIhhgtUk8VFjnIODlThdAoU0TbwDCT6EJEEKJECUDJUgtI0oIUbq17F8SQAktIIJcwgOBUEVMVQAMCMsAVOAo6hUj1gKIEyQPAKob5XqpAUxwQygNtPxWY69KgfxFXqxJFYHABVG2mQN8+fuDRnmpXgUPvmYcRENbtmaWm2DymAMKMr+nLXSaPqeAgohBlNpCeP5aDRMLizpERWuUEXTye1qrULJB3GRTG1Y+oBOW320dSDfr01Oqc72NTgjTa6o3ugnozG5felqHdlvneK8XbOxF20vPzdfW/X7g/X5TMordJfP//Dw/45wB4XMy8r8I4cntBbujR3L5Y/t/EYBTD8e5OLurBn8A3dPid8h7qLUAAAAASUVORK5CYII=","American Labor":"iVBORw0KGgoAAAANSUhEUgAAACgAAAAoBAMAAAB+0KVeAAAAJFBMVEUAAAAcM2WYnq7m5+hfbY4yRnOmsc5MVnJ3hJ+4w9dfX2AyTIPJar2IAAAADHRSTlMA/v7//v7+8vz/ov9jOXQRAAACvklEQVR42lWTTUwTYRiE59tvW7ZF292WnygILVZBQtLSRkQhUCJRTETjRWP8yXLBK8aDNzXxoDe5qbcaY0hMJBiNHlRELhAitCAgKKXlJ6EFSlsKtHS3ux6KCnOZvJPM5c0zBDt6PQzXZeyRXhAEQSj0ZC+SNSFr7LVOAGB2MjeOgrjlV55/IWG1PDJoixXId/+GhFdLxuFAj3mfmO4AQAEITbPGeHJZKvSSZGhiC2AAgm983ACWJog6aZY7svVbquBoQ1qCaK5i0AVQQFhMmpWATZ9kajnTQu3Msx4KwnGbjUF2cCmVngyQtl771BQFOek2+iqG7JmcKn9aKfCe+LhJIBCTYT1mQjHmmnoERRNmVxho8xX+0gVpxet19j6M0GOQPZQ0584mU67+O6E8LHqPbE5QOyip/HXG3PrIEICaRESyzxmjHH3BlX6q+dwSAoCcqO74omLjCbGqNn/iZh8AqIdVvxkkn+lwatTGhm4RAKIGJEyBYIYe4DHCTfM9AqCGt5WNcb1VS8+Fp+u2ylDE6XJWKrQ+yRUheQyQceZ9GZ0PxOIZ4kB9A66kCamQ1Qiq53jjvFFl/Dn7S4NVjCdkYYE4Tx22plgMMkBijFg9o7LN0eiq6VS3CUD9aKmbai5OsYnZq2HdyHDBWvmCJqwz9jKagE0Eq0lAxy5b9CDyuhykUut7Ocz8tpwdbIAaKbe26GQ/A22z3n5fcHvEfkqkGNvXXgyKgSfft1LhD5XWxExQWF55/Fzjo1DW2ouSYy3BAXucJp1Lq9E3IICt/OfOl1D29dDykgIKbFxPbGynAACZbau53gcGSM8rt5kYAKyP5ksWT5alH01dGw7FnieVioQ/2JfFJk1P5wZ059+ZjS+hPPjL51Nao669NdRNupT6/3hz9xaGAO2NMa5zF/P6hl4RKCkWdw9h72T+AOiyFvF9jm6HAAAAAElFTkSuQmCC"};
const partyImageCache=new Map();
const partyAliases={"democratic republican":"Democratic-Republican","democrat republican":"Democratic-Republican","republican democratic":"Democratic-Republican","jeffersonian republican":"Democratic-Republican","jeffersonian":"Democratic-Republican","anti administration":"Anti-Administration","pro administration":"Pro-Administration","adams":"Adams-Clay Republican","adams clay":"Adams-Clay Republican","adams clay republican":"Adams-Clay Republican","crawford":"Crawford Republican","crawford republican":"Crawford Republican","jackson":"Jacksonian","jackson republican":"Jackson Republican","anti jackson":"Anti-Jacksonian","anti jacksonian":"Anti-Jacksonian","national republican":"National Republican","anti masonic":"Anti-Masonic","anti mason":"Anti-Masonic","american":"American","know nothing":"American","free soil":"Free Soil","free soiler":"Free Soil","states rights":"Nullifier","states rights democrat":"Nullifier","states rights democratic":"Nullifier","nullifier":"Nullifier","law and order":"Law and Order","constitutional union":"Constitutional Union","union":"Unionist","unionist":"Unionist","unconditional union":"Unconditional Unionist","unconditional unionist":"Unconditional Unionist","national union":"National Union","anti lecompton democrat":"Anti-Lecompton Democrat","anti lecompton democratic":"Anti-Lecompton Democrat","anti lecompton":"Anti-Lecompton Democrat","liberal republican":"Liberal Republican","greenback labor":"Greenback","greenbacker":"Greenback","national":"Greenback","greenback":"Greenback","union labor":"Labor","labor":"Labor","readjuster democrat":"Readjuster","readjuster republican":"Readjuster","peoples":"Populist","people s":"Populist","populist":"Populist","silver republican":"Silver Republican","silver":"Silver","progressive republican":"Progressive","bull moose":"Progressive","progressive":"Progressive","prohibitionist":"Prohibition","prohibition":"Prohibition","farmer labor":"Farmer-Labor","american labor":"American Labor","socialist":"Socialist","independent democrat":"Independent","independent republican":"Independent","independent democratic":"Independent","independent whig":"Independent","nonpartisan":"Independent","conservative":"Conservative","opposition":"Opposition","anti nebraska":"Opposition","democratic":"Democrat","democrat":"Democrat","republican":"Republican"};
function normalizePartyLabel(p){return String(p||"Unknown").toLowerCase().replace(/[’']/g,"").replace(/[^a-z0-9]+/g," ").trim().replace(/ party$/,"");}
function canonicalParty(p,d){
 const k=normalizePartyLabel(p);
 if(k==="republican"&&d&&d<"1854-01-01")return d<"1825-03-04"?"Democratic-Republican":"Historical Republican";
 if(k==="democrat"&&d&&d<"1825-03-04")return "Democratic-Republican";
 return partyAliases[k]||p;
}
function suppliedPartyImage(p){const key=canonicalParty(p),data=suppliedPartyLogos[key];if(!data)return null;if(!partyImageCache.has(key)){const img=new Image();img.src="data:image/png;base64,"+data;partyImageCache.set(key,img);}return partyImageCache.get(key);}
for(const p of Object.keys(suppliedPartyLogos))suppliedPartyImage(p);
const atlasPartySymbols={"Federalist":"<circle cx=\"16\" cy=\"16\" r=\"14\" fill=\"#191919\"/><path d=\"M16 2v28M2 16h28M6 6l20 20M6 26L26 6\" stroke=\"#555\" stroke-width=\"1.5\"/><circle cx=\"16\" cy=\"16\" r=\"6\" fill=\"#151515\" stroke=\"#777\"/>","Democratic-Republican":"<circle cx=\"16\" cy=\"16\" r=\"14\" fill=\"#ad4440\"/><circle cx=\"16\" cy=\"16\" r=\"10\" fill=\"#f7f4e9\"/><circle cx=\"16\" cy=\"16\" r=\"6\" fill=\"#324f85\"/><path d=\"M16 2v4m0 20v4M2 16h4m20 0h4M6 6l3 3m14 14 3 3M6 26l3-3M23 9l3-3\" stroke=\"#333\" opacity=\".4\"/>","Whig":"<path d=\"M6 11L5 3l8 5h6l8-5-1 8 4 7-4 8-10 5L6 26l-4-8z\" fill=\"#8d9293\" stroke=\"#333\"/><path d=\"M3 16l10-5 3 5 3-5 10 5-5 7-8-5-8 5z\" fill=\"#292b2d\"/><path d=\"M8 16h3m10 0h3\" stroke=\"#eee\" stroke-width=\"2\"/><path d=\"M12 23l4 3 4-3-4-2z\" fill=\"#202020\"/>","Anti-Masonic":"<path d=\"M16 3L30 27H2Z\" fill=\"#eee\" stroke=\"#555\" stroke-width=\"1.4\"/><path d=\"M7 18q9-10 18 0-9 10-18 0\" fill=\"white\" stroke=\"#333\"/><circle cx=\"16\" cy=\"18\" r=\"4\" fill=\"#333\"/><path d=\"M5 5l22 22M27 5L5 27\" stroke=\"#b33e38\" stroke-width=\"3\"/>","Nullifier":"<path d=\"M3 5h26v22H3z\" fill=\"#235891\"/><path d=\"M16 8l2.2 5.6 6 .3-4.6 3.9 1.5 5.8-5.1-3.4-5.1 3.4 1.5-5.8-4.6-3.9 6-.3z\" fill=\"#fff\"/>","American":"<path d=\"M2 5h28v22H2z\" fill=\"#fff\"/><path d=\"M2 6h28M2 10h28M2 14h28M2 18h28M2 22h28M2 26h28\" stroke=\"#a33e3e\" stroke-width=\"2\"/><path d=\"M2 5h12v12H2z\" fill=\"#294d85\"/><path d=\"M5 8h1m3 0h1m2 0h1M5 11h1m3 0h1m2 0h1M5 14h1m3 0h1m2 0h1\" stroke=\"#fff\"/>","Liberty":"<path d=\"M5 25h23l-2-7C24 9 21 3 13 3 7 4 4 10 5 16l5 3z\" fill=\"#b54842\" stroke=\"#79302c\"/><path d=\"M7 25h21v4H7z\" fill=\"#8e3232\"/><path d=\"M10 6q11-3 13 10\" fill=\"none\" stroke=\"#e8a09a\" stroke-width=\"2\"/>","Free Soil":"<path d=\"M16 29V11\" stroke=\"#65482e\" stroke-width=\"2\"/><path d=\"M16 20Q2 19 3 8q13 0 13 12M16 15Q18 2 29 3q0 12-13 12\" fill=\"#5e8050\" stroke=\"#405b39\"/><path d=\"M4 29h24\" stroke=\"#98714b\" stroke-width=\"3\"/>","Unionist":"<path d=\"M2 13l7-6 8 3 6-2 7 7-7 10-6-3-4 3-11-8z\" fill=\"#d5b38c\" stroke=\"#664e38\" stroke-width=\"1.5\"/><path d=\"M9 8l8 8 4-3 8 7M8 20l5 5m-2-8 7 7M15 17l7 6\" fill=\"none\" stroke=\"#664e38\" stroke-width=\"1.5\"/>","Constitutional Union":"<path d=\"M6 4h21v23H8q-5 0-5-4V8q0-4 3-4z\" fill=\"#e7d6ac\" stroke=\"#795e39\"/><path d=\"M8 10h14M8 14h14M8 18h14M8 22h10\" stroke=\"#795e39\" stroke-width=\"1.5\"/>","Greenback":"<rect x=\"2\" y=\"6\" width=\"28\" height=\"20\" rx=\"2\" fill=\"#e4e9ce\" stroke=\"#4e7749\" stroke-width=\"2\"/><text x=\"16\" y=\"23\" font-family=\"Georgia\" font-weight=\"bold\" font-size=\"21\" text-anchor=\"middle\" fill=\"#4e7749\">$</text>","Readjuster":"<path d=\"M3 23l22-5 4 7-22 5z\" fill=\"#9a6f45\" stroke=\"#614327\"/><ellipse cx=\"6\" cy=\"26\" rx=\"4\" ry=\"4\" fill=\"#d6b58a\" stroke=\"#614327\"/><path d=\"M12 27L23 4\" stroke=\"#77502d\" stroke-width=\"3\"/><path d=\"M15 6l10-4 5 7-10 4z\" fill=\"#7e858a\" stroke=\"#333\"/>","Labor":"<path d=\"M7 14V7q0-4 4-4t4 4V5q4-4 7 0v2q6-2 6 4v8l-6 6v5H11v-5L5 18q-2-4 2-4z\" fill=\"#aa4942\" stroke=\"#762c28\"/><path d=\"M11 7v8m4-8v8m7-8v8M7 14h12l-5 5\" stroke=\"#762c28\" stroke-width=\"1.2\" fill=\"none\"/>","Silver":"<circle cx=\"16\" cy=\"16\" r=\"14\" fill=\"#c9cdd0\" stroke=\"#727b84\" stroke-width=\"2\"/><circle cx=\"16\" cy=\"16\" r=\"10\" fill=\"none\" stroke=\"#8b9298\"/><text x=\"16\" y=\"23\" font-family=\"Georgia\" font-size=\"20\" text-anchor=\"middle\" fill=\"#69737b\">$</text>","Progressive":"<path d=\"M8 14L4 5l3-3 3 8 3-7 2 1-1 10m10 0 4-9-3-3-3 8-3-7-2 1 1 10\" fill=\"none\" stroke=\"#795b3a\" stroke-width=\"3\"/><path d=\"M8 12h16l-2 9-4 9h-4l-4-9z\" fill=\"#785639\" stroke=\"#493723\"/><path d=\"M12 18h2m4 0h2\" stroke=\"#eee\" stroke-width=\"2\"/>","Prohibition":"<path d=\"M12 3h8v8l4 6v12H8V17l4-6z\" fill=\"#a84640\" stroke=\"#73312c\"/><path d=\"M8 18h16v6H8z\" fill=\"#f0ddd1\"/><path d=\"M3 4l26 24\" stroke=\"#8e2222\" stroke-width=\"3\"/>","Socialist":"<path d=\"M16 2l4.2 9.1 10 .9-7.5 6.7 2.3 10-9-5-9 5 2.3-10L1.8 12l10-.9z\" fill=\"#b43f3b\" stroke=\"#82302c\"/>","Independent":"<path d=\"M16 11l-4-4L1 4l3 11 8 5-4 7 8-3 8 3-4-7 8-5 3-11-11 3-4 4z\" fill=\"#8a7555\" stroke=\"#55472e\"/><path d=\"M13 9q2-5 7-3l3 3-5 1-2 5z\" fill=\"#ece7d7\"/><path d=\"M21 8l5 2-5 2z\" fill=\"#b68b40\"/>"};
const atlasPartyAliases={"States' Rights":"Nullifier","States Rights":"Nullifier","States' Rights Democrat":"Nullifier","Conservative":"Independent","Know Nothing":"American","Know-Nothing":"American","American Party":"American","Greenbacker":"Greenback","National":"Greenback","Greenback Labor":"Greenback","Greenback-Labor":"Greenback","Bull Moose":"Progressive","Prohibitionist":"Prohibition","Socialist Party":"Socialist","Free-Soil":"Free Soil","Anti-Mason":"Anti-Masonic","Anti Masonic":"Anti-Masonic","Democrat-Republican":"Democratic-Republican"};
function atlasPartySVG(p){
 const k=atlasPartyAliases[p]||p;let body=atlasPartySymbols[k];
 if(p==="Silver Republican")body='<path fill="#a6adb5" d="'+partyAnimals.Republican+'"/>';
 if(p==="Anti-Lecompton Democrat"||p==="Anti-Lecompton Democratic")body='<path fill="#577aa8" transform="scale(.73)" d="'+partyAnimals.Democrat+'"/><path d="M17 11h12v17H17z" fill="#e7d6ac" stroke="#795e39"/><path d="M19 16h8m-8 4h8m-8 4h5" stroke="#795e39"/><path d="M15 10l15 20m0-20L15 30" stroke="#b33e38" stroke-width="2.5"/>';
 if(p==="Opposition")body='<g transform="scale(.53)">'+atlasPartySymbols.Whig+'</g><g transform="translate(15 9) scale(.54)"><path fill="#b65b53" d="'+partyAnimals.Republican+'"/></g>';
 return body?'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'+body+'</svg>':"";
}
function atlasPartyImage(p){const svg=atlasPartySVG(p);if(!svg)return null;const key="atlas:"+p;if(!partyImageCache.has(key)){const img=new Image();img.src="data:image/svg+xml,"+encodeURIComponent(svg);partyImageCache.set(key,img);}return partyImageCache.get(key);}
for(const p of [...Object.keys(atlasPartySymbols),...Object.keys(atlasPartyAliases),"Silver Republican","Anti-Lecompton Democrat","Anti-Lecompton Democratic","Opposition"])atlasPartyImage(p);
const portraitPartyFiles={"washington":"WASHINGTON, George-President (BEP engraved portrait).jpg","clay":"Appleton's Clay Henry.jpg","crawford":"CRAWFORD, William H-Treasury (BEP engraved portrait).jpg","jackson":"JACKSON, Andrew-President (BEP engraved portrait).jpg","lincoln":"LINCOLN, Abraham-President (BEP engraved portrait).jpg","dorr":"Thomas Wilson Dorr engraving.jpg","greeley":"Appletons' Greeley Horace.jpg"};
const portraitPartyMap={"Pro-Administration":["washington",false],"Anti-Administration":["washington",true],"Adams-Clay Republican":["clay",false],"Crawford Republican":["crawford",false],"Jackson Republican":["jackson",false],"Jacksonian":["jackson",false],"Anti-Jacksonian":["jackson",true],"National Republican":["clay",false],"Law and Order":["dorr",true],"Unconditional Unionist":["lincoln",false],"National Union":["lincoln",false],"Liberal Republican":["greeley",false],"Jackson":["jackson",false],"Anti-Jackson":["jackson",true],"Adams-Clay":["clay",false],"Crawford":["crawford",false],"Unconditional Union":["lincoln",false]};
function partyPortrait(p){
 const spec=portraitPartyMap[p];if(!spec)return null;const key=spec[0];
 if(!partyImageCache.has("portrait:"+key)){const img=new Image();img.src="data/party-icons/"+key+".png";partyImageCache.set("portrait:"+key,img);}
 return {image:partyImageCache.get("portrait:"+key),cross:spec[1],source:"https://commons.wikimedia.org/wiki/File:"+encodeURIComponent(portraitPartyFiles[key])};
}
for(const p of Object.keys(portraitPartyMap))partyPortrait(p);
function partyBadge(ctx,p,x,y,d){
 p=canonicalParty(p,d);
 const portrait=partyPortrait(p);if(portrait?.image.complete&&portrait.image.naturalWidth){ctx.save();ctx.beginPath();ctx.arc(x,y,10,0,Math.PI*2);ctx.clip();ctx.drawImage(portrait.image,x-10,y-10,20,20);if(portrait.cross){ctx.strokeStyle='#b33e38';ctx.lineWidth=2.5;ctx.beginPath();ctx.moveTo(x-7,y-7);ctx.lineTo(x+7,y+7);ctx.moveTo(x+7,y-7);ctx.lineTo(x-7,y+7);ctx.stroke();}ctx.restore();return;}
 const logo=suppliedPartyImage(p)||atlasPartyImage(p);if(logo?.complete&&logo.naturalWidth){ctx.drawImage(logo,x-10,y-10,20,20);return;}
 ctx.save();
 if(partyAnimals[p]){ctx.translate(x-9,y-10);ctx.scale(.6,.6);ctx.fillStyle=colors[p]||"#988767";ctx.fill(new Path2D(partyAnimals[p]));ctx.fillStyle="#fff";ctx.fill(new Path2D("M9 10l1 2 2 .3-1.5 1.5.4 2-1.9-1-1.9 1 .4-2L6 12.3l2-.3z M16 10l1 2 2 .3-1.5 1.5.4 2-1.9-1-1.9 1 .4-2-1.5-1.5 2-.3z"));}
 else{ctx.fillStyle=colors[p]||"#988767";ctx.fillRect(x-5,y-5,10,10);}
 ctx.restore();
}
function full(m){return m.name.official_full||[m.name.first,m.name.middle,m.name.last,m.name.suffix].filter(Boolean).join(" ");}
const admission={"DE":"1787-12-07","PA":"1787-12-12","NJ":"1787-12-18","GA":"1788-01-02","CT":"1788-01-09","MA":"1788-02-06","MD":"1788-04-28","SC":"1788-05-23","NH":"1788-06-21","VA":"1788-06-25","NY":"1788-07-26","NC":"1789-11-21","RI":"1790-05-29","VT":"1791-03-04","KY":"1792-06-01","TN":"1796-06-01","OH":"1803-03-01","LA":"1812-04-30","IN":"1816-12-11","MS":"1817-12-10","IL":"1818-12-03","AL":"1819-12-14","ME":"1820-03-15","MO":"1821-08-10","AR":"1836-06-15","MI":"1837-01-26","FL":"1845-03-03","TX":"1845-12-29","IA":"1846-12-28","WI":"1848-05-29","CA":"1850-09-09","MN":"1858-05-11","OR":"1859-02-14","KS":"1861-01-29","WV":"1863-06-20","NV":"1864-10-31","NE":"1867-03-01","CO":"1876-08-01","ND":"1889-11-02","SD":"1889-11-02","MT":"1889-11-08","WA":"1889-11-11","ID":"1890-07-03","WY":"1890-07-10","UT":"1896-01-04","OK":"1907-11-16","NM":"1912-01-06","AZ":"1912-02-14","AK":"1959-01-03","HI":"1959-08-21"};
const firstSenators={TX:"1846-02-21",IA:"1848-12-07",WI:"1848-06-08"};

// Congressional representation, not a second admission to statehood.
// Conditional omnibus act dates are distinguished from seating dates.
const reconstruction={
 SC:["1860-12-20","1868-06-25","1868-07-15"],
 MS:["1861-01-09","1870-02-23","1870-02-25"],
 FL:["1861-01-10","1868-06-25","1868-07-01"],
 AL:["1861-01-11","1868-06-25","1868-07-13"],
 GA:["1861-01-19","1870-07-15","1871-02-01"],
 LA:["1861-01-26","1868-06-25","1868-07-09"],
 TX:["1861-02-01","1870-03-30","1870-03-31"],
 VA:["1861-04-17","1870-01-26","1870-01-26"],
 AR:["1861-05-06","1868-06-22","1868-06-23"],
 NC:["1861-05-20","1868-06-25","1868-07-14"],
 TN:["1861-06-08","1866-07-24","1866-07-24"]
};
function reconstructionStatus(s,d,items){
 const dates=reconstruction[s];
 // Preserve actual serving members, including loyalist delegations.
 if(!dates||items.length||d<dates[0])return null;
 const [secession,act,seated]=dates;
 const source="https://www.senate.gov/about/parties-leadership/party-division.shtml";
 if(s==="GA"&&chamber==="rep"&&d>="1868-07-25"&&d<"1869-03-05")return null;
 if(d<act)return {label:d<"1865-12-13"?"No recorded delegation — Civil War":"No recorded delegation — Reconstruction",color:"#a99b88",detail:(s==="GA"?"Final readmission to representation: ":"Readmission legislation: ")+act,source};
 // Senate seating can lag the act. Never substitute a seating date for a legal term start.
 if(chamber==="sen"&&d<seated)return {label:"Readmission enacted — awaiting Senate seating",color:"#e8e2cf",detail:"Readmission legislation: "+act+" · First returning senator seated: "+seated,source};
 return null;
}

function senateStateStatus(s,d,items){
 if(chamber!=="sen")return null;
 if(!admission[s])return {label:"No Senate representation — territory or district",color:"#dce3e7"};
 if(d<admission[s])return {label:"Not yet admitted to the Union",color:"#dce3e7",detail:"Statehood: "+admission[s]};
 if(items.length)return null;
 const first=firstSenators[s]||members.flatMap(m=>m.terms||[]).filter(t=>t.type==="sen"&&t.state===s).map(t=>t.legal_start||t.start).sort()[0];
 if(first&&d<first)return {label:"State admitted; first senators not yet recorded in office",color:"#e8e2cf",detail:"First recorded service: "+first};
 return null;
}
function roster(d){
 const rows=members.flatMap(m=>(m.terms||[]).filter(t=>t.type===chamber&&(t.legal_start||t.start)<=d&&d<t.end).map(t=>({m,t,p:party(t,d)})));
 if(chamber!=="sen")return rows;
 for(let i=rows.length-1;i>=0;i--)if(!admission[rows[i].t.state]||d<admission[rows[i].t.state]||(firstSenators[rows[i].t.state]&&d<firstSenators[rows[i].t.state]))rows.splice(i,1);
 const byId=new Map(members.map(m=>[m.id.bioguide,m]));
 for(const [state,refs] of Object.entries(senateReference)){
 if(!admission[state]||d<admission[state]||(firstSenators[state]&&d<firstSenators[state]))continue;
   const present=new Set(rows.filter(x=>x.t.state===state).map(x=>x.m.id.bioguide));
   for(const ref of refs){
     if(!(ref.start<=d&&(!ref.end||d<ref.end))||present.has(ref.id))continue;
     const m=byId.get(ref.id);
     if(!m)continue;
     // Only supplement missing people, not remove source members at uncertain transition dates.
     if(present.size>=2)continue;
     const ts=m.terms.filter(t=>t.type==="sen"&&t.state===state);
     const nearest=ts.sort((a,b)=>Math.abs(Date.parse(a.start)-Date.parse(d))-Math.abs(Date.parse(b.start)-Date.parse(d)))[0];
     const t={type:"sen",state,start:ref.start,end:ref.end||"Present",reference_source:ref.source,party:nearest?.party||"Unknown",party_affiliations:nearest?.party_affiliations||[]};
     rows.push({m,t,p:party(t,d)});present.add(ref.id);
   }
 }
 return rows;
}
let education={}, educationStatuses={}, institutions={}, conferences={}, lawGroups={}, selectedSchool="", selectedEntry=null;
let professions={}, professionsLoaded=false;
let people={},peopleLoaded=false;
const zodiacSigns=[["Capricorn","♑",120],["Aquarius","♒",219],["Pisces","♓",321],["Aries","♈",420],["Taurus","♉",521],["Gemini","♊",621],["Cancer","♋",723],["Leo","♌",823],["Virgo","♍",923],["Libra","♎",1023],["Scorpio","♏",1122],["Sagittarius","♐",1222]];
function zodiac(m){const b=m.bio?.birthday;if(!/^\d{4}-\d{2}-\d{2}$/.test(b||""))return null;const n=Number(b.slice(5,7))*100+Number(b.slice(8));return zodiacSigns.find(s=>n<s[2])||zodiacSigns[0];}
function birthplaceMatch(m,t,kind){const b=people[m.id.bioguide]?.birthplace;if(!b||!b.state&&!b.foreign)return kind==="unknown";if(kind==="foreign")return b.foreign;if(kind==="in")return b.state===t.state;if(kind==="out")return !!b.foreign||!!b.state&&b.state!==t.state;return false;}
let military={}, militaryStatuses={}, militaryIndex={branches:[],wars:[]};
const keyOf=s=>String(s).normalize("NFKC").trim().toLowerCase();
function affiliation(e,date){
 if(e.verification==="unverified_secondary")return false;
 if(!["degree","graduated","attendance","faculty"].includes(e.relation))return false;
 const year=e.start_year||e.year;
 return !year||year<=Number(date.slice(0,4));
}
// Use the same date-sensitive party classification as the normal map.
let partySearchIndex=[];
function termPartyNames(t){
 const start=t.legal_start||t.start;
 const dates=new Set([start,...(t.party_affiliations||[]).map(a=>a.start)]);
 // Account for the atlas's historical Republican naming transitions.
 for(const d of ["1825-03-04","1854-01-01"])if(start<=d&&d<t.end)dates.add(d);
 return new Set([...dates].filter(d=>d&&start<=d&&d<t.end).map(d=>party(t,d)));
}
function buildPartySearchIndex(){
 const index=new Map();
 for(const m of members)for(const t of m.terms||[]){
   for(const name of termPartyNames(t)){
     if(!index.has(name))index.set(name,new Set());
     index.get(name).add(m.id.bioguide);
   }
 }
 partySearchIndex=[...index].map(([name,ids])=>({name,count:ids.size})).sort((a,b)=>b.count-a.count||a.name.localeCompare(b.name));
}
function schoolMatch(x,date,allTime=false){
 if(selectedEntry?.politicalParty){const name=selectedEntry.politicalParty;return allTime?(x.m.terms||[]).some(t=>t.type===chamber&&termPartyNames(t).has(name)):!!x.t&&(x.p||party(x.t,date))===name;}
 if(selectedEntry?.zodiac)return zodiac(x.m)?.[0]===selectedEntry.zodiac;
 if(selectedEntry?.gender)return x.m.bio?.gender===selectedEntry.gender;
 if(selectedEntry?.demographic){const row=people[x.m.id.bioguide];if(!row)return false;const groups=row.demographics||[];return selectedEntry.demographic==="White (estimated)"?groups.length===0:groups.some(g=>g.group===selectedEntry.demographic);}
 if(selectedEntry?.birthplace)return allTime?(x.m.terms||[]).some(t=>t.type===chamber&&birthplaceMatch(x.m,t,selectedEntry.birthplace)):!!x.t&&birthplaceMatch(x.m,x.t,selectedEntry.birthplace);
 if(selectedEntry?.profession)return (professions[x.m.id.bioguide]||[]).some(e=>e.profession===selectedEntry.profession&&(allTime||(e.year?e.year<=Number(date.slice(0,4)):e.documented_by?e.documented_by<=date:true)));
 if(selectedEntry?.military){return (military[x.m.id.bioguide]||[]).some(e=>{const year=Number(date.slice(0,4));if(!allTime&&e.start_year&&e.start_year>year)return false;const f=selectedEntry.military;return f==="all"||f==="us"&&((e.branch.startsWith("United States ")&&e.branch!=="United States Merchant Marine")||["National Guard","Union Army","Continental Army"].includes(e.branch))||f==="confederate"&&["Confederate States Army","Confederate States Navy"].includes(e.branch)||f==="branch"&&(e.branch===selectedEntry.branch||selectedEntry.branch==="United States Army"&&["Union Army","Continental Army"].includes(e.branch))||f==="war"&&(e.wars||[]).includes(selectedEntry.war)&&(!selectedEntry.branch||e.branch===selectedEntry.branch)||f==="reserveBranch"&&e.component==="Reserve"&&e.branch===selectedEntry.branch||f==="component"&&(e.component===selectedEntry.component||e.branch===selectedEntry.component);});}
 return (education[x.m.id.bioguide]||[]).some(e=>{
 if(!selectedEntry||!(allTime?e.verification!=="unverified_secondary"&&["degree","graduated","attendance","faculty"].includes(e.relation):affiliation(e,date)))return false;
 const key=keyOf(e.institution);
 if(selectedEntry.lawGroup)return selectedEntry.schools.includes(key)&&e.level==="law";
 if(selectedEntry.lawOnly)return key===selectedEntry.key&&e.level==="law";
 if(selectedEntry.conference)return selectedEntry.schools.includes(key);
 return key===selectedEntry.key&&(!selectedEntry.subdivision||e.subdivision===selectedEntry.subdivision);
});}
function renderEducation(info,id,date){
 const rows=education[id];const block=document.createElement("div");block.className="education";
 const title=document.createElement("strong");title.textContent="Education";block.append(title);
 const status=educationStatuses[id];
 if(status?.status!=="college_documented"){
 const labels={missing_biography:"Education unknown — biography unavailable.",no_college_documented:"No college attendance documented by explicit biographical statement.",partial_education:"Some education documented; college attendance unknown.",needs_review:"Education mentioned in biography; extraction needs review.",education_not_documented:"Education unknown — biography does not document education."};
 const p=document.createElement("p");p.textContent=labels[status?.status]||"Education information not yet available.";if(status?.evidence)p.title=status.evidence;block.append(p);}

 for(const e of rows||[]){
 const line=document.createElement("div");line.className="education-row";
 const inst=institutions[keyOf(e.institution)];
 if(inst?.logo){const link=document.createElement("a");link.href=inst.logo_source||inst.logo;link.target="_blank";link.rel="noopener";link.title="Insignia source and licensing";const img=document.createElement("img");img.src=inst.logo;img.alt=inst.name+" insignia";img.loading="lazy";img.onerror=()=>link.remove();link.append(img);line.append(link);}
 const label=document.createElement("span");const year=e.start_year||e.year;
 label.textContent=e.institution+(e.school!==e.institution?" ("+e.school+")":"")+" · "+(e.degree||e.relation)+(year?" · "+year:" · date unknown")+(year&&year>Number(date.slice(0,4))?" (not established by selected date)":"");if(e.verification==="unverified_secondary")label.textContent+=" · Unverified secondary-source lead";label.title=e.evidence;line.append(label);if(e.source){const source=document.createElement("a");source.href=e.source;source.textContent="Source";source.target="_blank";source.rel="noopener";line.append(source);}block.append(line);}
 info.append(block);
}
const branchSeals={
"United States Army":"Seal of the US Department of the Army.svg",
"United States Navy":"Seal of the United States Department of the Navy.svg",
"United States Marine Corps":"Emblem of the United States Marine Corps.svg",
"United States Air Force":"Seal of the United States Department of the Air Force.svg",
"United States Coast Guard":"Seal of the United States Coast Guard.svg",
"United States Space Force":"Seal of the United States Space Force.svg"
};
Object.assign(branchSeals,{"Confederate States Army":"Seal of the Confederate States.svg","Confederate States Navy":"Seal of the Confederate States.svg","National Guard":"National Guard Bureau.svg","United States Army Reserve":"Seal of the United States Army Reserve.svg","United States Navy Reserve":"Seal of the United States Navy Reserve.svg","United States Air Force Reserve":"U.S. Air Force Reserve emblem.svg","United States Marine Corps Reserve":"US Marine Corps Reserve badge.svg","United States Coast Guard Reserve":"Seal of the United States Coast Guard Reserve.svg"});
const warIcons={"Global War on Terror":"★","American Revolutionary War":"⚔","War of 1812":"⚓","Mexican–American War":"⚔","American Civil War":"⚔","Spanish–American War":"⚓","Philippine–American War":"⚔","World War I":"✚","World War II":"★","Korean War":"✪","Vietnam War":"✪","Gulf War":"◆","War in Afghanistan":"▲","Iraq War":"◆","Black Hawk War":"⚔","Seminole Wars":"⚔","Texas Revolution":"★"};
function branchLogo(branch){return branchSeals[branch]?"https://commons.wikimedia.org/wiki/Special:FilePath/"+encodeURIComponent(branchSeals[branch])+"?width=96":null;}
function militaryIcon(parent,symbol){const el=document.createElement("span");el.className="military-icon";el.textContent=symbol;el.setAttribute("aria-hidden","true");parent.append(el);}
function renderPeople(info,m,t){
 const row=people[m.id.bioguide],sign=zodiac(m),b=row?.birthplace;
 if(!sign&&!b&&!row?.demographics?.length&&!m.bio?.gender)return;
 const block=document.createElement("div");block.className="education";
 const title=document.createElement("strong");title.textContent="Personal background";block.append(title);
 if(["M","F"].includes(m.bio?.gender)){const line=document.createElement("p");line.textContent=m.bio.gender==="M"?"Male":"Female";block.append(line);}
 if(row&&!(row.demographics||[]).length){const line=document.createElement("p");line.textContent="White (estimated; not individually verified)";line.title="Not listed on the imported minority rosters. Roster coverage is incomplete.";block.append(line);}
 if(sign){const line=document.createElement("p");line.textContent=sign[1]+" "+sign[0]+" · "+m.bio.birthday;block.append(line);}
 if(b){const line=document.createElement("p");const link=document.createElement("a");link.href=b.source;link.target="_blank";link.rel="noopener";link.textContent=b.place;line.append(document.createTextNode("Born: "),link,document.createTextNode(b.state||b.foreign?" · "+(birthplaceMatch(m,t,"in")?"In state represented":b.foreign?"Born abroad":"Outside state represented"):" · State not established"));block.append(line);}
 for(const g of row?.demographics||[]){const line=document.createElement("p");const link=document.createElement("a");link.href=g.source;link.target="_blank";link.rel="noopener";link.textContent=g.group;line.append(link);block.append(line);}
 info.append(block);
}
function renderProfessions(info,id,date){
 if(!professionsLoaded)return;
 const rows=professions[id]||[];
 if(!rows.length)return;
 const block=document.createElement("div");block.className="education";
 const title=document.createElement("strong");title.textContent="Professional background";block.append(title);
 for(const p of [...new Set(rows.map(r=>r.profession))]){
   const evidence=rows.filter(r=>r.profession===p);
   const e=evidence.find(r=>r.documented_by&&r.documented_by<=date||r.year&&r.year<Number(date.slice(0,4)))||evidence[0];
   const line=document.createElement("div");line.className="education-row";
   militaryIcon(line,({"Lawyers":"⚖","Physicians":"⚕","State legislature":"▤","State executive":"★","Federal executive":"◆"})[p]||"◆");
   const link=document.createElement("a");link.href=e.source;link.target="_blank";link.rel="noopener";link.textContent=p==="Lawyers"?"Lawyer / legal profession":p==="Physicians"?"Physician":p;link.title=evidence.map(r=>r.evidence).join("\n");line.append(link);
   const note=document.createElement("span");note.textContent=[e.office,e.year?"Documented "+e.year+(e.end_year?"–"+e.end_year:""):e.documented_by?(e.date_basis?.includes("presumed")?"Date unknown; presumed before ":"Documented by ")+e.documented_by:"Date not established"].filter(Boolean).join(" · ");line.append(note);block.append(line);
 }
 info.append(block);
}
function renderMilitary(info,id,date){
 const block=document.createElement("div");block.className="education";
 const title=document.createElement("strong");title.textContent="Military service";block.append(title);
 const rows=military[id]||[],status=militaryStatuses[id];
 if(!rows.length){const p=document.createElement("p");p.textContent=status==="explicit_no_service"?"No military service (explicitly documented).":status==="missing_biography"?"Military service unknown — biography unavailable.":status==="not_documented"?"Military service not documented in available biography.":"Military service data unavailable.";block.append(p);}
 for(const e of rows){
   const line=document.createElement("div");line.className="education-row";
   const logo=branchLogo(e.component==="Reserve"?e.branch+" Reserve":e.component==="National Guard"?"National Guard":e.branch)||branchLogo(e.branch);
   if(logo){const seal=document.createElement("img");seal.src=logo;seal.alt=e.branch+" seal";seal.loading="lazy";seal.onerror=()=>{seal.remove();militaryIcon(line,"⚔");};line.append(seal);}
   else militaryIcon(line,"⚔");
   const a=document.createElement("a");a.href=e.source;a.target="_blank";a.rel="noopener";a.textContent=e.branch;a.title=e.evidence;line.append(a);
   const t=document.createElement("span");t.textContent=[e.component,e.start_year?(e.start_year+(e.end_year?"–"+e.end_year:"")):"Dates unknown",...(e.wars||[]).map(w=>(warIcons[w]||"⚔")+" "+w),!(e.wars||[]).length?"Conflict not documented":null,e.start_year&&e.start_year>Number(date.slice(0,4))?"Not established by selected date":null].filter(Boolean).join(" · ");t.title=e.evidence;line.append(t);block.append(line);
 }
 info.append(block);
}
const searchNorm=s=>keyOf(s).replace(/[^a-z0-9 ]/g,"").replace(/\s+/g," ");
function searchEntries(){
 const q=searchNorm($("school-input").value);
 if(!q)return [];
 const entries=[], used=new Set();
 const matches=terms=>terms.some(t=>searchNorm(t).includes(q));
 const allParties=["party","parties","political party","political parties","party affiliation"].some(s=>searchNorm(s)===q);
 const partySearchAliases={Democrat:["Democratic","Democratic Party","Democrats","DNC"],Republican:["Republican Party","Republicans","GOP"],"Democratic-Republican":["Jeffersonian Republican"],American:["Know Nothing"],Progressive:["Bull Moose"],Populist:["People's Party"],Independent:["Independents","Nonpartisan"]};
 const partyHits=partySearchIndex.filter(({name})=>allParties||matches([name,name+" Party",...(partySearchAliases[name]||[]),...Object.keys(partyAliases).filter(k=>partyAliases[k]===name)]));
 partyHits.sort((a,b)=>Number(searchNorm(b.name)===q)-Number(searchNorm(a.name)===q)||b.count-a.count||a.name.localeCompare(b.name));
 for(const {name} of partyHits){
   const portrait=partyPortrait(name), image=portrait?.image||suppliedPartyImage(name)||atlasPartyImage(name);
   entries.push({politicalParty:name,label:name+" — political party",depth:0,logo:image?.src,partySVG:animalSVG(name)||atlasPartySVG(name),partyColor:colors[name]||"#988767"});
 }

 const allZodiac=matches(["Zodiac signs","Astrology","Star signs"]);
 for(const [name,symbol] of zodiacSigns)if(allZodiac||matches([name]))entries.push({zodiac:name,label:name+" — zodiac",symbol,depth:0});
 {
   const allBirth=matches(["Birthplace","Birth state","Nativity","Born"]);
   for(const [birthplace,label,aliases] of [["in","Born in state represented",["in state","native born","home state"]],["out","Born outside state represented",["out of state","non native","born elsewhere"]],["foreign","Born abroad",["foreign born","outside United States"]],["unknown","Birthplace unknown",["unknown birthplace"]]])if(allBirth||matches([label,...aliases]))entries.push({birthplace,label,symbol:"⌖",depth:0});
   const allDemo=matches(["Demographics","Ethnicity","Race","Ethnic background"]);
   if(allDemo||matches(["White","Caucasian"]))entries.push({demographic:"White (estimated)",label:"White — estimated from roster complement",symbol:"◆",depth:0});
   for(const [gender,label] of [["M","Male"],["F","Female"]])if(allDemo||matches(["Gender","Sex",label,gender==="M"?"Men":"Women"]))entries.push({gender,label,symbol:gender==="M"?"♂":"♀",depth:0});
   for(const [demographic,aliases] of [["Black / African American",["black","african american"]],["Hispanic / Latino",["hispanic","latino","latina"]],["Asian / Pacific Islander American",["asian american","pacific islander","aapi"]],["American Indian / Alaska Native",["native american","american indian","alaska native"]]])if(allDemo||matches([demographic,...aliases]))entries.push({demographic,label:demographic+" — documented roster",symbol:"◆",depth:0});
 }

 if(professionsLoaded){
   const allProf=matches(["Professions","Occupations","Professional backgrounds"]);const gov=matches(["Government service","Public office","Government experience"]);
   for(const [profession,aliases,symbol] of [["Lawyers",["lawyer","attorney","attorneys","legal profession","barrister","prosecutor"],"⚖"],["Physicians",["doctor","doctors","physician","medical doctor","surgeon","medical profession"],"⚕"],["State legislature",["state legislative service","state senator","state representative","state assembly","state house","state senate","state legislator"],"▤"],["State executive",["state executive service","governor","lieutenant governor","state attorney general","state government executive"],"★"],["Federal executive",["federal executive service","executive branch","cabinet","president","vice president","ambassador","federal agency","white house"],"◆"]]){
     if(allProf||gov&&!["Lawyers","Physicians"].includes(profession)||matches([profession,...aliases]))entries.push({profession,label:profession+" — documented professional background",symbol,depth:0});
   }
 }
 const all=matches(["Military Service — All branches","Veterans","All military institutions","Armed forces"]);
 const us=matches(["United States Military","United States Armed Forces","US military","US armed forces"]);
 const conf=matches(["Confederate Military","Confederate States military","Confederacy","CSA","CSN"]);
 const reserveQuery=matches(["reserve","reserves","military reserves"]) && q.length>=3;
 const branchTree=[
   ["United States Army","Army",["us army","Union Army","Continental Army"],true],
   ["United States Navy","Navy",["us navy"],true],
   ["United States Marine Corps","Marine Corps",["marines","usmc"],true],
   ["United States Air Force","Air Force",["usaf"],true],
   ["United States Coast Guard","Coast Guard",["uscg"],true],
   ["United States Space Force","Space Force",["ussf"],false],
   ["National Guard","National Guard",["guard"],false]
 ];
 const militaryRows=[];
 const branchEntry=(branch,label,depth)=>({military:"branch",branch,label,depth,logo:branchLogo(branch),symbol:"⚔"});
 if(all)militaryRows.push({military:"all",label:"Military Service — All branches",depth:0,symbol:"⚔"});
 const showUS=all||us||reserveQuery||branchTree.some(([branch,label,aliases,reserve])=>matches([branch,label,...aliases,...(reserve?[label+" Reserve",label+" Reserves"]:[])]));
 if(showUS){
   const depth=all?1:0;
   militaryRows.push({military:"us",label:"United States Military",depth,symbol:"⚔"});
   for(const [branch,label,aliases,reserve] of branchTree){
     if(!(all||us||matches([branch,label,...aliases,...(reserve?[label+" Reserve",label+" Reserves"]:[])])||(reserve&&reserveQuery)))continue;
     militaryRows.push(branch==="National Guard"?{military:"component",component:"National Guard",label,depth:depth+1,logo:branchLogo(branch),symbol:"⚔"}:branchEntry(branch,label,depth+1));
     if(reserve)militaryRows.push({military:"reserveBranch",branch,label:label+" Reserve",depth:depth+2,logo:branchLogo(branch+" Reserve"),symbol:"⚔"});
     if(branch==="United States Army")for(const historical of ["Union Army","Continental Army"])militaryRows.push(branchEntry(historical,historical,depth+2));
   }
 }
 const confBranches=[["Confederate States Army","Confederate Army"],["Confederate States Navy","Confederate Navy"]];
 if(all||conf||confBranches.some(([branch,label])=>matches([branch,label]))){
   const depth=all?1:0;
   militaryRows.push({military:"confederate",label:"Confederate Military",depth,logo:branchLogo("Confederate States Army"),symbol:"⚔"});
   for(const [branch,label] of confBranches)militaryRows.push(branchEntry(branch,label,depth+1));
 }
 const otherBranches=[["State militia","State militia"],["United States Merchant Marine","Merchant Marine"]];
 const other=otherBranches.filter(([branch,label])=>all||matches([branch,label]));
 if(other.length)for(const [branch,label] of other)militaryRows.push(branchEntry(branch,label,all?1:0));
 entries.push(...militaryRows);
 const warAliases={"Global War on Terror":["gwot","global war on terrorism","war on terror","post 9/11","post 9 11"],"War in Afghanistan":["afghanistan","afghan war","operation freedoms sentinel"],"Iraq War":["iraq","operation iraqi freedom","operation new dawn"],"World War I":["wwi","ww1","first world war"],"World War II":["wwii","ww2","second world war"],"American Civil War":["civil war"],"American Revolutionary War":["revolutionary war"],"Mexican–American War":["mexican war"]};
 for(const w of militaryIndex.wars){
   if(matches([w.name,...(warAliases[w.name]||[])]))entries.push({military:"war",war:w.name,label:w.name+" — documented service",symbol:warIcons[w.name]||"⚔",depth:0});
 }
 function addUniversity(key,depth=0,withChildren=true){
   const i=institutions[key];if(!i)return;
   const id=key+"|";if(used.has(id))return;used.add(id);
   entries.push({key,label:i.name,depth,logo:i.logo});
   if(withChildren)for(const sub of i.subdivisions||[]){
      const sid=key+"|"+sub;if(used.has(sid))continue;used.add(sid);
      entries.push({key,subdivision:sub,label:i.name+" — "+sub,depth:depth+1,logo:i.logo});
   }
 }
 for(const [name,schools] of Object.entries(lawGroups)){
   if(!["t14","t-14","top 14","top fourteen","t14 law schools"].some(a=>searchNorm(a).includes(q)))continue;
   entries.push({lawGroup:name,schools:schools.map(keyOf),label:"T14 Law Schools — all fourteen",depth:0});
   for(const school of schools){const key=keyOf(school),i=institutions[key];entries.push({key,lawOnly:true,label:school+" — Law School",depth:1,logo:i?.logo});}
 }
 for(const [name,schools] of Object.entries(conferences)){
   const aliases=name==="Ivy League"?["ivy league","ivy leauge","ivy"]:name==="SEC"?["sec","southeastern conference"]:name==="ACC"?["acc","atlantic coast conference"]:[name];
   if(!aliases.some(a=>searchNorm(a).includes(q)))continue;
   entries.push({conference:name,schools:schools.map(keyOf),label:name+" — all universities",depth:0});
   for(const school of schools)addUniversity(keyOf(school),1,false);
 }
 const hits=Object.entries(institutions).filter(([k,i])=>[i.name,...(i.aliases||[])].some(n=>searchNorm(n).includes(q))).sort((a,b)=>{
   const rank=i=>searchNorm(i.name)===q?0:searchNorm(i.name).startsWith(q)?1:2;
   return rank(a[1])-rank(b[1])||(b[1].count||0)-(a[1].count||0)||a[1].name.localeCompare(b[1].name);
 });
 for(const [key] of hits.slice(0,25))addUniversity(key);
 return entries;
}
function selectEntry(entry){
 if((entry.birthplace||entry.demographic)&&!peopleLoaded){$("school-count").textContent="Background data is still loading or unavailable. Try again shortly.";return;}
 selectedEntry=entry;selectedSchool=entry.label;$("school-input").value=entry.label;
 $("school-results").hidden=true;draw();
}
function updateSchoolList(){
 const el=$("school-results");el.replaceChildren();const rows=searchEntries();
 el.hidden=!$("school-input").value.trim();
 for(const entry of rows){
   const btn=document.createElement("button");btn.type="button";btn.className="school-result";btn.style.paddingLeft=(12+entry.depth*22)+"px";
   if(entry.logo){const img=document.createElement("img");img.src=entry.logo;img.alt="";img.onerror=()=>{img.remove();if(entry.symbol)militaryIcon(btn,entry.symbol);};btn.append(img);}
   if(!entry.logo&&entry.partySVG){const badge=document.createElement("span");badge.innerHTML=entry.partySVG;badge.style.cssText="display:inline-flex;width:25px;height:25px";if(badge.firstElementChild)badge.firstElementChild.style.cssText="width:25px;height:25px";btn.append(badge);}
   else if(!entry.logo&&entry.politicalParty){const badge=document.createElement("span");badge.style.cssText="display:inline-block;width:14px;height:14px;background:"+entry.partyColor;btn.append(badge);}
   if(!entry.logo&&entry.symbol)militaryIcon(btn,entry.symbol);
   const text=document.createElement("span");text.textContent=entry.depth&&entry.subdivision?entry.subdivision:entry.label;btn.append(text);
   btn.onclick=()=>selectEntry(entry);el.append(btn);
 }
 if(!rows.length){const msg=document.createElement("div");msg.className="school-no-result";msg.textContent="No matching background or institution.";el.append(msg);}
}
$("school-input").oninput=updateSchoolList;
$("school-input").onfocus=updateSchoolList;
$("school-input").onkeydown=e=>{if(e.key==="Escape")$("school-results").hidden=true;if(e.key==="Enter"){e.preventDefault();const rows=searchEntries();if(rows.length)selectEntry(rows[0]);}};
$("school-clear").onclick=()=>{selectedEntry=null;selectedSchool="";$("school-input").value="";$("school-count").textContent="";$("school-results").hidden=true;draw();};
document.addEventListener("click",e=>{if(!e.target.closest(".school-tracker"))$("school-results").hidden=true;});
Promise.all([json("data/education/members.json"),json("data/education/institutions.json"),json("data/education/conferences.json"),json("data/education/statuses.json"),json("data/education/law_groups.json")]).then(([a,b,c,s,l])=>{education=a;institutions=b;conferences=c;educationStatuses=s;lawGroups=l; $("school-count").textContent="Search institutions, professions, service or demographics";}).catch(()=>{$("school-count").textContent="Education data not available in this deployment.";});
json("data/education/people-members.json?v=backgrounds-2").then(data=>{people=data;peopleLoaded=true;if(!$("school-results").hidden)updateSchoolList();if(selectedEntry?.birthplace||selectedEntry?.demographic)draw();}).catch(e=>console.warn("Personal background unavailable",e));
json("data/education/profession-members.json").then(data=>{professions=data;professionsLoaded=true;if(selectedEntry?.profession)draw();}).catch(e=>console.warn("Professional backgrounds unavailable",e));
Promise.all([json("data/education/military-members.json"),json("data/education/military-statuses.json"),json("data/education/military-institutions.json")]).then(([m,s,i])=>{military=m;militaryStatuses=s;militaryIndex=i;if(selectedEntry?.military)draw();}).catch(()=>{});
$("school-input").placeholder="Search institutions, parties, professions or backgrounds";
function card(item){const {m,t,p:rawParty}=item;const p=canonicalParty(rawParty,$("date").value);const div=document.createElement("div");div.className="member";const id=m.id.bioguide;const img=document.createElement("img");img.loading="lazy";img.alt="";const portraitSources=["https://unitedstates.github.io/images/congress/225x275/"+id+".jpg","https://bioguide.congress.gov/bioguide/photo/"+id.charAt(0)+"/"+id+".jpg","https://historycms.house.gov/uploadedImages/People/Listing/"+id.charAt(0)+"/"+id+".jpg"];let portraitIndex=0;img.referrerPolicy="no-referrer";img.onerror=()=>{portraitIndex++;if(portraitIndex<portraitSources.length)img.src=portraitSources[portraitIndex];else img.remove();};img.src=portraitSources[0];div.append(img);const info=document.createElement("div");const a=document.createElement("a");a.href="https://bioguide.congress.gov/search/bio/"+encodeURIComponent(id);a.target="_blank";a.rel="noopener";a.textContent=full(m);info.append(a);const p1=document.createElement("p");const badge=document.createElement("span");const portrait=partyPortrait(p);const logo=suppliedPartyImage(p)||atlasPartyImage(p);if(portrait){const icon=portrait.image.cloneNode();icon.alt="";icon.style.cssText="width:26px;height:26px;object-fit:cover;border-radius:50%";badge.append(icon);if(portrait.cross){const cross=document.createElement("span");cross.textContent="×";cross.style.cssText="position:absolute;inset:0;color:#b33e38;font:bold 32px Georgia;line-height:24px;text-align:center";badge.append(cross);}icon.onerror=()=>{badge.replaceChildren();badge.style.background=colors[p]||"#988767";};}else if(atlasPartySVG(p)){badge.innerHTML=atlasPartySVG(p);badge.firstElementChild.style.cssText="width:24px;height:24px";}else if(logo){const icon=logo.cloneNode();icon.alt="";icon.style.cssText="width:26px;height:26px;object-fit:contain";badge.append(icon);}else if(partyAnimals[p])badge.innerHTML=animalSVG(p);else badge.textContent="";badge.title=(p===rawParty?p:rawParty+" — "+p)+(portrait?" — custom atlas portrait; source: "+portrait.source:suppliedPartyImage(p)?" — supplied historical emblem":logo?" — custom atlas identifier":"");badge.setAttribute("aria-hidden","true");badge.style.cssText=(portrait||logo||partyAnimals[p])?"display:inline-flex;position:relative;vertical-align:middle;margin-right:6px;width:24px;height:24px":"display:inline-block;width:10px;height:10px;margin-right:6px;background:"+(colors[p]||"#988767");p1.append(badge,document.createTextNode([p==="Historical Republican"?rawParty:p,t.state,chamber==="rep"?"District "+(t.district===0?"At-large":t.district):"Senate"].join(" · ")));info.append(p1);const p2=document.createElement("p");p2.textContent=(t.legal_start||t.start)+" – "+t.end+(t.legal_start_inferred?" (term start inferred; service recorded from "+t.start+")":"");info.append(p2);if(t.reference_source){const src=document.createElement("a");src.href=t.reference_source;src.textContent="Official Senate historical service record";src.target="_blank";src.rel="noopener";info.append(src);}renderPeople(info,m,t);renderEducation(info,id,$("date").value);renderProfessions(info,id,$("date").value);renderMilitary(info,id,$("date").value);div.append(info);return div;}
// House Radio-Television Gallery, updated 2026-11-30; sworn-in dates are
// documented endpoints, not independently determined legal term dates.
const houseVacancies=[["NY",11,"2015-01-03","2015-05-12","Michael Grimm","Resigned before taking oath","https://history.house.gov/DropdownTemplate?htmlContentID=36507224025&id=36507224009"],["MS",1,"2015-02-06","2015-06-09","Alan Nunnelee","Death","https://history.house.gov/DropdownTemplate?htmlContentID=36507224025&id=36507224009"],["IL",18,"2015-03-31","2015-09-17","Aaron Schock","Resignation","https://history.house.gov/DropdownTemplate?htmlContentID=36507224025&id=36507224009"],["OH",8,"2015-10-31","2016-06-09","John Boehner","Resignation","https://history.house.gov/DropdownTemplate?htmlContentID=36507224025&id=36507224009"],["PA",2,"2016-06-23","2016-11-14","Chaka Fattah","Resignation","https://history.house.gov/DropdownTemplate?htmlContentID=36507224025&id=36507224009"],["HI",1,"2016-07-20","2016-11-14","Mark Takai","Death","https://history.house.gov/DropdownTemplate?htmlContentID=36507224025&id=36507224009"],["KY",1,"2016-09-06","2016-11-14","Ed Whitfield","Resignation","https://history.house.gov/DropdownTemplate?htmlContentID=36507224025&id=36507224009"],["CA",44,"2016-12-04","2017-01-03","Janice Hahn","Resignation","https://history.house.gov/DropdownTemplate?htmlContentID=36507224025&id=36507224009"],["MI",10,"2016-12-31","2017-01-03","Candice Miller","Resignation","https://history.house.gov/DropdownTemplate?htmlContentID=36507224025&id=36507224009"],["FL",1,"2025-01-03","2025-04-02","Matt Gaetz","Did not take office in the 119th Congress"],["FL",6,"2025-01-20","2025-04-02","Mike Waltz","Resignation"],["TX",18,"2025-03-05","2026-02-02","Sylvester Turner","Death"],["AZ",7,"2025-03-13","2025-11-12","Raúl Grijalva","Death"],["VA",11,"2025-05-21","2025-09-10","Gerald Connolly","Death"],["TN",7,"2025-07-20","2025-12-04","Mark Green","Resignation"],["NJ",11,"2025-11-20","2026-04-20","Mikie Sherrill","Resignation"],["GA",14,"2026-01-05","2026-04-14","Marjorie Taylor Greene","Resignation"],["CA",1,"2026-01-06","2026-06-10","Doug LaMalfa","Death"],["CA",14,"2026-04-14","2026-09-02","Eric Swalwell","Resignation"],["TX",23,"2026-04-14",null,"Tony Gonzales","Resignation"],["FL",20,"2026-04-21",null,"Sheila Cherfilus-McCormick","Resignation"],["GA",13,"2026-04-22","2026-09-01","David Scott","Death"],["OK",1,"2026-11-27","2026-11-30","Kevin Hern","Resignation"]];
function vacancyFor(s,di,d){if(chamber!=="rep")return null;if(s==="AK"&&[0,1].includes(Number(di))&&d>="1973-01-03"&&d<"1973-03-06")return ["AK",0,"1973-01-03","1973-03-06","Nick Begich","Death; seat vacant at opening of 93rd Congress","https://history.house.gov/People/Detail?id=21071"];return houseVacancies.find(v=>v[0]===s&&v[1]===Number(di)&&v[2]<=d&&(!v[3]||d<v[3]));}
function show(title,items,vacancy,stateStatus){const el=$("roster");el.hidden=false;el.replaceChildren();const h=document.createElement("h2");h.textContent=title;el.append(h);if(!items.length){const p=document.createElement("p");p.textContent=stateStatus?stateStatus.label:vacancy?"Vacant — "+vacancy[5]:"No matching service record — vacancy or unresolved data.";el.append(p);if(stateStatus?.detail){const detail=document.createElement("p");detail.textContent=stateStatus.detail;el.append(detail);}if(stateStatus?.source){const a=document.createElement("a");a.href=stateStatus.source;a.textContent="Official congressional history";a.target="_blank";a.rel="noopener";el.append(a);}if(vacancy){const details=document.createElement("p");details.textContent="Previous member: "+vacancy[4]+" · Vacant since "+vacancy[2]+(vacancy[3]?" · Successor sworn in "+vacancy[3]:"");el.append(details);const a=document.createElement("a");a.href=vacancy[6]||"https://radiotv.house.gov/house-data/party-breakdown";a.textContent="Official House vacancy record";a.target="_blank";a.rel="noopener";el.append(a);}}items.forEach(i=>el.append(card(i)));}
async function json(url){const r=await fetch(url);if(!r.ok)throw Error(url+" ("+r.status+")");return r.json();}
function classifyMap(g,rows,d){const index=new Map();for(const x of rows){const k=x.t.state+":"+(chamber==="rep"?x.t.district:"all");if(!index.has(k))index.set(k,[]);index.get(k).push(x);}const features=g.features;const stateDistricts=new Map();for(const f of features){const s=stateCode(f.properties.state);if(!stateDistricts.has(s))stateDistricts.set(s,new Set());stateDistricts.get(s).add(Number(f.properties.district));}return features.map(f=>{const s=stateCode(f.properties.state),di=f.properties.district;let items=index.get(s+":"+(chamber==="rep"?di:"all"))||[];if(chamber==="rep"){const statewide=rows.filter(x=>x.t.state===s);const only=stateDistricts.get(s)?.size===1;if(f.properties.statewide||(only&&Number(di)===0)){items=statewide;}else if(only&&Number(di)===1&&statewide.every(x=>[0,1].includes(Number(x.t.district)))){items=statewide;}else if(Number(di)>0){items=[...items,...statewide.filter(x=>Number(x.t.district)===0)];}}const title=f.properties.state+(chamber==="rep"?" · "+(di===0?"At-large":"District "+di):" · Senate");const stateStatus=reconstructionStatus(s,d,items)||senateStateStatus(s,d,items);const vacancy=items.length===0?vacancyFor(s,di,d):null;const parties=[...new Set(items.map(x=>x.p))];const color=stateStatus?stateStatus.color:vacancy?"#e8e2cf":selectedSchool?(items.some(x=>schoolMatch(x,d))?"#cba34b":"#c5c9cc"):parties.length===1?(colors[parties[0]]||"#988767"):"#b5b5b5";return {f,s,di,items,title,stateStatus,vacancy,parties,color};});}
async function draw(){const n=++generation,d=$("date").value,c=congress(d);$("congress").textContent=c+" Congress";updateSession(d,c);$("slider").value=c;active=roster(d);if(selectedSchool){const count=new Set(active.filter(x=>schoolMatch(x,d)).map(x=>x.m.id.bioguide)).size;const total=new Set(members.filter(m=>(m.terms||[]).some(t=>t.type===chamber)&&schoolMatch({m},d,true)).map(m=>m.id.bioguide)).size;const name=chamber==="rep"?"House":"Senate";const stat=$("school-count");stat.textContent=count.toLocaleString("en-US")+" members on selected date · "+total.toLocaleString("en-US")+" members all time ("+name+")";stat.title=(selectedEntry?.demographic==="White (estimated)"?"Estimated residual category: absent from imported minority rosters, not confirmed ethnicity. ":"")+"Unique members in the selected chamber. Undated affiliations count in historical snapshots; known future start years are excluded."+(selectedEntry?.conference?" Modern conference cohort.":selectedEntry?.lawGroup?" Traditional T14 cohort.":"");}$("roster").hidden=true;$("roster").replaceChildren();$("status").textContent=active.length+" recorded members. Loading district boundaries…";layer.clearLayers();try{const key=(chamber==="rep"?"congress":"senate")+"-"+c;if(!cache.has(key))cache.set(key,await json("data/"+key+".json"));if(n!==generation)return;const g=cache.get(key);selected=null;let matched=new Set();for(const {f,s,di,items,title,stateStatus,vacancy,parties,color} of classifyMap(g,active,d)){items.forEach(x=>matched.add(x));const shape=L.geoJSON(f,{style:{color:"#555",weight:.7,fillColor:color,fillOpacity:1}});shape.eachLayer(p=>{if(p._path){p._path.removeAttribute("tabindex");p._path.style.outline="none";}});shape.on("click",()=>{if(selected)selected.shape.setStyle({color:"#555",weight:.7,fillOpacity:1});selected={shape,style:{color:"#555",weight:.7,fillColor:color,fillOpacity:1}};shape.setStyle({color:"#202020",weight:3,fillOpacity:1});shape.bringToFront();show(title,items,vacancy,stateStatus);});layer.addLayer(shape);shape.eachLayer(p=>{if(p._path){p._path.removeAttribute("tabindex");p._path.style.outline="none";} });if(!selectedSchool&&parties.length>1){const svg=map.getPanes().overlayPane.querySelector("svg");if(svg){let defs=svg.querySelector("defs");if(!defs){defs=document.createElementNS("http://www.w3.org/2000/svg","defs");svg.prepend(defs);}const id="stripe-"+n+"-"+s+"-"+(di??"state");const pat=document.createElementNS(svg.namespaceURI,"pattern");pat.setAttribute("id",id);pat.setAttribute("patternUnits","userSpaceOnUse");pat.setAttribute("width",8);pat.setAttribute("height",8);pat.setAttribute("patternTransform","rotate(45)");parties.forEach((p,i)=>{const rect=document.createElementNS(svg.namespaceURI,"rect");rect.setAttribute("x",i*8/parties.length);rect.setAttribute("width",8/parties.length);rect.setAttribute("height",8);rect.setAttribute("fill",colors[p]||"#988767");pat.append(rect);});defs.append(pat);shape.setStyle({fillColor:"url(#"+id+")"});shape.on("click",()=>shape.setStyle({fillColor:"url(#"+id+")"}));shape.eachLayer(p=>{p.on("add",()=>p.setStyle({fillColor:"url(#"+id+")"}));});}}} $("status").textContent=active.length+" recorded members · "+matched.size+" matched to boundaries · "+d;}catch(e){if(n===generation)$("status").textContent=active.length+" recorded members. Geographic data unavailable for Congress "+c+"; run the data build workflow.";}}
// Official Senate historical lame-duck session ranges (1940–2024).
const lame={
76:["1940-11-07","1941-01-03","1940-11-07","1941-01-02"],77:["1942-11-05","1942-12-16"],78:["1944-11-14","1944-12-19"],80:["1948-12-31","1948-12-31"],81:["1950-11-27","1951-01-02"],83:["1954-11-08","1954-12-02",null,null],91:["1970-11-16","1971-01-02"],93:["1974-11-18","1974-12-20"],96:["1980-11-12","1980-12-16"],97:["1982-11-29","1982-12-23","1982-11-29","1982-12-21"],103:["1994-11-30","1994-12-01","1994-11-29","1994-11-29"],105:[null,null,"1998-12-17","1998-12-19"],106:["2000-11-14","2000-12-15","2000-11-13","2000-12-15"],107:["2002-11-07","2002-11-20","2002-11-07","2002-11-22"],108:["2004-11-16","2004-12-08","2004-11-16","2004-12-07"],109:["2006-11-13","2006-12-08"],110:["2008-11-17","2008-12-11","2008-11-19","2008-12-10"],111:["2010-11-04","2010-12-22","2010-11-15","2010-12-22"],112:["2012-11-06","2013-01-02"],113:["2014-11-12","2014-12-16","2014-11-12","2014-12-12"],114:["2016-11-15","2017-01-03","2016-11-14","2017-01-03"],115:["2018-11-09","2019-01-03"],116:["2020-11-09","2021-01-03"],117:["2022-11-14","2023-01-03"],118:["2024-11-12","2025-01-03"]};
function updateSession(d,c){
 const el=$("session");if(!el)return;
 const range=lame[c];const i=chamber==="rep"&&range?.length===4?2:0;
 const isLame=range?.[i]&&range[i]<=d&&d<=range[i+1];
 const opening=({92:"1971-01-21",94:"1975-01-14",96:"1979-01-15"}[c]&&d<{92:"1971-01-21",94:"1975-01-14",96:"1979-01-15"}[c])||(chamber==="rep"&&historicalOpenings[c]&&d<historicalOpenings[c])||members.flatMap(m=>m.terms||[]).some(t=>t.type===chamber&&t.legal_start&&t.legal_start<=d&&d<t.start);
 el.textContent=isLame?" · Lame-duck session":opening?" · Before opening meeting":"";
 el.title=isLame?"Official Senate historical lame-duck session date range; includes recesses and pro forma meetings.":opening?"The first meeting is later than constitutional term commencement; some legal officeholder start dates are not independently verified.":"";
}
function representativeDate(c){return historicalOpenings[c]||({92:"1971-01-21",94:"1975-01-14",96:"1979-01-15"}[c])||beginning(c); }
function setDate(d){$("date").value=d>today()?today():d<"1789-03-04"?"1789-03-04":d;draw();}
$("date").max=today();$("date").value=today();
(function initDateJump(){
 const panel=$("date-jump-panel"),button=$("date-jump"),century=$("jump-century"),decade=$("jump-decade"),year=$("jump-year");
 if(!panel||!button||!century||!decade||!year)return;
 const min=1789,max=Number(today().slice(0,4));
 function fill(el,values,label,selected){el.replaceChildren(...values.map(v=>{const o=document.createElement("option");o.value=String(v);o.textContent=label(v);return o;}));if(values.includes(selected))el.value=String(selected);}
 function years(a,b){return Array.from({length:Math.max(0,b-a+1)},(_,i)=>a+i);}
 function syncYears(y){const d=Number(decade.value);fill(year,years(Math.max(min,d),Math.min(max,d+9)),v=>String(v),y);}
 function syncDecades(y){const c=Number(century.value);fill(decade,years(Math.floor(Math.max(c,min)/10),Math.floor(Math.min(c+99,max)/10)).map(v=>v*10),v=>v+"s",Math.floor(y/10)*10);syncYears(y);}
 function close(){panel.hidden=true;button.setAttribute("aria-expanded","false");}
 button.onclick=()=>{if(!panel.hidden){close();return;}const y=Number($("date").value.slice(0,4))||max;fill(century,years(17,Math.floor(max/100)).map(v=>v*100),v=>v+"s",Math.floor(y/100)*100);syncDecades(y);panel.hidden=false;button.setAttribute("aria-expanded","true");century.focus();};
 century.onchange=()=>syncDecades(Math.max(min,Number(century.value)));
 decade.onchange=()=>syncYears(Math.max(min,Number(decade.value)));
 $("jump-go").onclick=()=>{setDate(year.value+"-03-04");close();button.focus();};
 document.addEventListener("pointerdown",e=>{if(!panel.hidden&&!panel.contains(e.target)&&!button.contains(e.target))close();});
 panel.addEventListener("keydown",e=>{if(e.key==="Escape"){close();button.focus();}});
})();
$("date").onchange=()=>{if($("date").value)draw();};$("slider").oninput=()=>setDate(representativeDate(Number($("slider").value)));$("prev").onclick=()=>setDate(representativeDate(Math.max(1,congress($("date").value)-1)));$("next").onclick=()=>setDate(representativeDate(Math.min(congress(today()),congress($("date").value)+1)));$("today").onclick=()=>setDate(today());for(const [id,t] of [["house","rep"],["senate","sen"]])$(id).onclick=()=>{chamber=t;$("house").setAttribute("aria-pressed",String(t==="rep"));$("senate").setAttribute("aria-pressed",String(t==="sen"));draw();};
Promise.all(["legislators-current.json","legislators-historical.json","membership-audit.json"].map(x=>json(base+x)).concat([json(base+"senate-reference.json").catch(()=>({}))])).then(([current,historical,audit,reference])=>{senateReference=reference;historicalOpenings=audit.historical_house_openings||{};const all=[current,historical];const merged=new Map();for(const m of all.flat()){const id=m.id.bioguide;if(!merged.has(id)){merged.set(id,m);continue;}const old=merged.get(id);const terms=new Map([...old.terms,...m.terms].map(t=>[[t.type,t.state,t.district,t.start,t.end].join(":"),t]));merged.set(id,{...m,terms:[...terms.values()]});}members=[...merged.values()];buildPartySearchIndex();if(!$("school-results").hidden)updateSchoolList();const partyAudit=new Map();for(const m of members)for(const t of m.terms||[]){for(const a of [{party:t.party,start:t.start},...(t.party_affiliations||[])]){if(!a.party)continue;const key=canonicalParty(a.party,a.start),id=a.party+" → "+key;let row=partyAudit.get(id);if(!row){row={raw:a.party,canonical:key,first:a.start,last:a.start,members:new Set()};partyAudit.set(id,row);}row.members.add(m.id.bioguide);if(a.start<row.first)row.first=a.start;if(a.start>row.last)row.last=a.start;}}window.partyIconAudit=[...partyAudit.values()].map(r=>({...r,members:r.members.size,icon:!!(partyAnimals[r.canonical]||suppliedPartyImage(r.canonical)||atlasPartySVG(r.canonical)||portraitPartyMap[r.canonical])})).sort((a,b)=>Number(a.icon)-Number(b.icon)||b.members-a.members);console.table(window.partyIconAudit);$("slider").max=congress(today());draw();}).catch(e=>{$("status").textContent="Unable to retrieve congressional membership: "+e.message;});


// GIF export: optional panel, fixed viewport, shared map classification.
// No changes to the live map, and no image or data uploads.
(function initGifExport(){
 const style=document.createElement("style");
 style.textContent="#gif-export{position:absolute;bottom:20px;right:8px;z-index:1000;text-align:left;font-family:Century Schoolbook,Georgia,serif;font-size:13px;color:#252525;max-width:calc(100% - 16px)}#gif-export button,#gif-export input,#gif-export select{font:inherit;padding:5px 8px}#gif-toggle{background:#f0f8ff;border:1px solid #687985;box-shadow:0 1px 4px #0002;color:#26394c}#gif-panel{width:286px;max-width:100%;padding:12px;border:1px solid #687985;background:#f0f8ff;box-shadow:0 2px 8px #0003;border-radius:3px;margin-bottom:5px;max-height:calc(100% - 35px);overflow:auto}#gif-panel[hidden]{display:none}#gif-panel label{display:block;margin:8px 0 3px}#gif-panel input[type=date],#gif-panel select{width:100%;min-width:0}#gif-panel .gif-dates{display:grid;grid-template-columns:1fr 1fr;gap:6px}#gif-panel p{margin:6px 0;font-size:12px}#gif-panel progress{width:100%;accent-color:#651d28}#gif-panel a{display:inline-block;margin-top:6px}#gif-panel button:disabled{opacity:.55;cursor:default}#gif-panel .gif-heading{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #c7cbd1;padding-bottom:6px}#gif-panel .gif-heading button{border:0;background:transparent;padding:0 4px}#gif-export:not(:has(#gif-panel[hidden])){top:8px;bottom:auto}#gif-panel img{width:100%;height:auto;display:block;margin-top:6px}";
 document.head.append(style);
 const wrap=document.createElement("div");wrap.id="gif-export";
 wrap.innerHTML='<div id="gif-panel" hidden><div class="gif-heading"><strong>Animated map</strong><button id="gif-close" type="button" aria-label="Close">×</button></div><p id="gif-context"></p><label for="gif-mode">Map type</label><select id="gif-mode"><option value="current">Current map / institution</option><option value="party">Party distribution</option></select><div class="gif-dates"><div><label for="gif-start">From</label><input type="date" id="gif-start" min="1789-03-04" value="1789-03-04"></div><div><label for="gif-end">To</label><input type="date" id="gif-end" min="1789-03-04"></div></div><label for="gif-step">Frame interval</label><select id="gif-step"><option value="congress">Each Congress</option><option value="year">Each year</option><option value="decade">Each decade</option></select><label for="gif-speed">Speed</label><select id="gif-speed"><option value="500">Slow (2 fps)</option><option value="200" selected>Normal (5 fps)</option><option value="100">Fast (10 fps)</option></select><p id="gif-count"></p><button type="button" id="gif-start-button">Generate GIF</button> <button type="button" id="gif-cancel" hidden>Cancel</button><progress id="gif-progress" hidden></progress><p id="gif-status" role="status" aria-live="polite"></p><a id="gif-download" hidden download>Download GIF</a></div><button id="gif-toggle" type="button" aria-expanded="false" aria-controls="gif-panel">Generate GIF</button>';
 $("map").append(wrap);L.DomEvent.disableClickPropagation(wrap);L.DomEvent.disableScrollPropagation(wrap);
 // Prevent Leaflet's keyboard handler from hijacking form inputs.
 for(const name of ["keydown","keyup","keypress"])wrap.addEventListener(name,e=>e.stopPropagation());
 const panel=$("gif-panel"),toggle=$("gif-toggle"),status=$("gif-status"),go=$("gif-start-button"),cancel=$("gif-cancel"),progress=$("gif-progress"),download=$("gif-download");
 $("gif-start").max=$("gif-end").max=today();$("gif-end").value=today();
 let running=false,aborted=false,objectUrl=null;
 function frameDates(){
   const a=$("gif-start").value,b=$("gif-end").value,step=$("gif-step").value;
   if(!a||!b||a>b||a<"1789-03-04"||b>today())return [];
   const dates=[a];
   if(step==="congress"){
     for(let n=congress(a)+1;beginning(n)<=b&&n<=congress(b);n++){
       const d=representativeDate(n);if(d>a&&d<b)dates.push(d);
     }
   }else{
     for(let y=Number(a.slice(0,4))+(step==="year"?1:10);y<=Number(b.slice(0,4));y+=step==="year"?1:10){
       const d=y+"-01-03";if(d>a&&d<b)dates.push(d);
     }
   }
   if(b!==a)dates.push(b);return [...new Set(dates)].sort();
 }
 function refresh(){
   const dates=frameDates();$("gif-count").textContent=dates.length?dates.length+" frames · "+(dates.length*Number($("gif-speed").value)/1000).toFixed(1)+" seconds":"Choose a valid date range.";
   $("gif-context").textContent=(chamber==="rep"?"House":"Senate")+" · "+($("gif-mode").value==="party"||!selectedEntry?"Political parties":selectedEntry.label);
   go.disabled=running||!dates.length||!members.length;
 }
 function expand(open){panel.hidden=!open;toggle.setAttribute("aria-expanded",String(open));if(open)refresh();}
 toggle.onclick=()=>expand(panel.hidden);$("gif-close").onclick=()=>expand(false);
 for(const id of ["gif-start","gif-end","gif-step","gif-speed","gif-mode"])$(id).addEventListener("change",refresh);
 document.addEventListener("click",()=>{if(!panel.hidden&&!running)refresh();});
 cancel.onclick=()=>{aborted=true;status.textContent="Cancelling…";};
 const yieldUI=()=>new Promise(resolve=>setTimeout(resolve,0));
 function stripe(ctx,parties){
   const tile=document.createElement("canvas");tile.width=tile.height=48;
   const t=tile.getContext("2d");t.translate(24,24);t.rotate(Math.PI/4);
   for(let x=-72,i=0;x<72;x+=6,i++){t.fillStyle=colors[parties[i%parties.length]]||"#988767";t.fillRect(x,-72,6,144);}
   return ctx.createPattern(tile,"repeat");
 }
 function renderFrame(canvas,g,rows,d,snapshot,projection,i,total){
   const ctx=canvas.getContext("2d",{willReadFrequently:true}),w=canvas.width,h=canvas.height;
   const ch=chamber,entry=selectedEntry,school=selectedSchool;
   let classified;
   try{chamber=snapshot.chamber;selectedEntry=snapshot.entry;selectedSchool=snapshot.entry?snapshot.label:"";classified=classifyMap(g,rows,d);}
   finally{chamber=ch;selectedEntry=entry;selectedSchool=school;}
   ctx.fillStyle="#f0f8ff";ctx.fillRect(0,0,w,h);
   ctx.fillStyle="#651d28";ctx.fillRect(0,0,w,5);ctx.fillRect(0,8,w,2);
   ctx.fillStyle="#252525";ctx.textAlign="center";ctx.font="bold 23px Century Schoolbook, Georgia, serif";ctx.fillText("Map of the United States Congress",w/2,37,w-32);
   ctx.font="17px Century Schoolbook, Georgia, serif";
   ctx.fillText((snapshot.chamber==="rep"?"House":"Senate")+" · "+snapshot.label,w/2,62,w-24);
   ctx.font="bold 15px Century Schoolbook, Georgia, serif";
   ctx.fillText(d+" · "+congress(d)+" Congress",w/2,83);
   const top=94,bottom=h-57;
   ctx.save();ctx.beginPath();ctx.rect(12,top,w-24,bottom-top);ctx.clip();
   ctx.fillStyle="#dce7ee";ctx.fillRect(12,top,w-24,bottom-top);
   const patterns=new Map();
   function polys(row){const g=row.f.geometry;return !g?[]:g.type==="Polygon"?[g.coordinates]:g.type==="MultiPolygon"?g.coordinates:[];}
   function drawRows(group,project){
     for(const row of group){
       const pp=polys(row);if(!pp.length)continue;
       ctx.beginPath();
       for(const poly of pp)for(const ring of poly){
         let started=false;
         for(const xy of ring){const p=project(xy);if(!Number.isFinite(p.x)||!Number.isFinite(p.y))continue;if(started)ctx.lineTo(p.x,p.y);else ctx.moveTo(p.x,p.y);started=true;}
         if(started)ctx.closePath();
       }
       let fill=row.color;
       if(!snapshot.entry&&row.parties.length>1){
         const k=row.parties.join("|");if(!patterns.has(k))patterns.set(k,stripe(ctx,row.parties));fill=patterns.get(k);
       }
       ctx.fillStyle=fill;ctx.fill("evenodd");ctx.strokeStyle="#555";ctx.lineWidth=.65;ctx.stroke();
     }
   }
   drawRows(classified.filter(row=>!["AK","HI"].includes(row.s)),projection);
   function inset(state,label,x,y,width,height,centralLongitude){
     if(d<admission[state])return;
     const group=classified.filter(row=>row.s===state);
     if(!group.length)throw new Error("Missing "+label+" geometry for "+d);
     // Unwrap longitude around the state's central meridian (Alaska crosses the date line).
     const raw=xy=>{let lon=xy[0];while(lon-centralLongitude>180)lon-=360;while(lon-centralLongitude< -180)lon+=360;const p=map.project([xy[1],lon],4);return {x:p.x,y:p.y};};
     let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity;
     for(const row of group)for(const poly of polys(row))for(const ring of poly)for(const xy of ring){
       const p=raw(xy);if(!Number.isFinite(p.x)||!Number.isFinite(p.y))continue;
       minX=Math.min(minX,p.x);maxX=Math.max(maxX,p.x);minY=Math.min(minY,p.y);maxY=Math.max(maxY,p.y);
     }
     if(!Number.isFinite(minX))return;
     const sx=Math.max(1,maxX-minX),sy=Math.max(1,maxY-minY),scale=Math.min((width-12)/sx,(height-23)/sy);
     const project=xy=>{const p=raw(xy);return {x:x+width/2+(p.x-(minX+maxX)/2)*scale,y:y+17+(height-23)/2+(p.y-(minY+maxY)/2)*scale};};
     ctx.save();ctx.fillStyle="#dce7ee";ctx.fillRect(x,y,width,height);
     ctx.beginPath();ctx.rect(x+1,y+16,width-2,height-17);ctx.clip();drawRows(group,project);ctx.restore();
     ctx.strokeStyle="#555";ctx.lineWidth=.8;ctx.strokeRect(x,y,width,height);
     ctx.fillStyle="#252525";ctx.font="12px Century Schoolbook, Georgia, serif";ctx.textAlign="left";ctx.fillText(label,x+6,y+13);
   }
   inset("AK","Alaska",20,bottom-104,185,98,-150);
   inset("HI","Hawaii",213,bottom-104,135,98,-157);
   ctx.restore();ctx.strokeStyle="#333";ctx.lineWidth=1;ctx.strokeRect(12,top,w-24,bottom-top);
   ctx.textAlign="left";ctx.font="13px Century Schoolbook, Georgia, serif";
   if(snapshot.entry){
     let matches;
     try{selectedEntry=snapshot.entry;matches=new Set(rows.filter(x=>schoolMatch(x,d)).map(x=>x.m.id.bioguide)).size;}finally{selectedEntry=entry;}
     ctx.fillStyle="#cba34b";ctx.fillRect(16,bottom+9,12,12);ctx.fillStyle="#252525";ctx.fillText(matches+" documented members",34,bottom+19);
   }else{
     let x=16;const counts={};for(const row of rows)counts[row.p]=(counts[row.p]||0)+1;
     for(const [p,n] of Object.entries(counts).sort((a,b)=>b[1]-a[1])){
       const label=p+" "+n,sz=ctx.measureText(label).width+30;if(x+sz>w-12)break;
       partyBadge(ctx,p,x+8,bottom+15,d);ctx.fillStyle="#252525";ctx.fillText(label,x+20,bottom+19);x+=sz;
     }
   }
   ctx.fillStyle="#c7cbd1";ctx.fillRect(16,h-24,w-32,3);ctx.fillStyle="#651d28";ctx.fillRect(16,h-24,(w-32)*(i+1)/total,3);
   ctx.fillStyle="#555";ctx.font="10px Century Schoolbook, Georgia, serif";ctx.fillText("nikolairura1.github.io/congress-map/ · Lewis et al. / Congress Legislators",16,h-8);
 }
 go.onclick=async()=>{
   if(running)return;const dates=frameDates();if(!dates.length||!members.length)return;
   const entry=$("gif-mode").value==="party"?null:selectedEntry;
   const snapshot={chamber,entry,label:entry?entry.label:"Political party distribution"};
   const canvas=document.createElement("canvas");canvas.width=960;canvas.height=720;
   const zoom=4, nw=map.project([50,-125],zoom),se=map.project([24,-66],zoom);
   const scale=Math.min((canvas.width-48)/(se.x-nw.x),(canvas.height-57-94-114)/(se.y-nw.y));
   const projection=xy=>{const p=map.project([xy[1],xy[0]],zoom);return {x:canvas.width/2+(p.x-(nw.x+se.x)/2)*scale,y:94+(canvas.height-57-94-114)/2+(p.y-(nw.y+se.y)/2)*scale};};
   running=true;aborted=false;go.disabled=true;cancel.hidden=false;progress.hidden=false;progress.max=dates.length;progress.value=0;
   download.hidden=true;if(objectUrl){URL.revokeObjectURL(objectUrl);objectUrl=null;}
   const controls=["gif-start","gif-end","gif-step","gif-speed","gif-mode"];controls.forEach(id=>$(id).disabled=true);
   try{
     status.textContent="Loading GIF encoder…";
     const {GIFEncoder,quantize,applyPalette}=await import("https://cdn.jsdelivr.net/npm/gifenc@1.0.3/dist/gifenc.esm.js");
     const gif=GIFEncoder(),delay=Number($("gif-speed").value);
     let lastKey="",g=null;
     for(let i=0;i<dates.length;i++){
       if(aborted)throw new Error("Cancelled");
       const d=dates[i],key=(snapshot.chamber==="rep"?"congress":"senate")+"-"+congress(d);
       status.textContent="Rendering "+(i+1)+" of "+dates.length+" · "+d;await yieldUI();
       if(key!==lastKey){g=cache.get(key)||await json(base+key+".json");lastKey=key;}
       // Use the historical shape when available, otherwise the statewide outline from the current Senate map.
       const missing=["AK","HI"].filter(s=>d>=admission[s]&&!g.features.some(f=>stateCode(f.properties.state)===s&&f.geometry&&f.geometry.coordinates?.length));
       if(missing.length){const fallback=cache.get("senate-119")||await json(base+"senate-119.json");g={...g,features:[...g.features.filter(f=>!missing.includes(stateCode(f.properties.state))),...fallback.features.filter(f=>missing.includes(stateCode(f.properties.state))).map(f=>({...f,properties:{...f.properties,district:0,statewide:true}}))]};}
       if(aborted)throw new Error("Cancelled");
       if(!g||!Array.isArray(g.features)||!g.features.length)throw new Error("Missing map boundaries for Congress "+congress(d));
       let rows;const ch=chamber;try{chamber=snapshot.chamber;rows=roster(d);}finally{chamber=ch;}
       renderFrame(canvas,g,rows,d,snapshot,projection,i,dates.length);
       const pixels=canvas.getContext("2d",{willReadFrequently:true}).getImageData(0,0,canvas.width,canvas.height).data;
       const palette=quantize(pixels,256);gif.writeFrame(applyPalette(pixels,palette),canvas.width,canvas.height,{palette,delay,repeat:0});
       progress.value=i+1;await yieldUI();
     }
     if(aborted)throw new Error("Cancelled");
     gif.finish();const blob=new Blob([gif.bytes()],{type:"image/gif"});objectUrl=URL.createObjectURL(blob);
     download.href=objectUrl;download.download=(snapshot.chamber==="rep"?"house":"senate")+"-"+snapshot.label.toLowerCase().replace(/[^a-z0-9]+/g,"-")+"-"+dates[0]+"-"+dates[dates.length-1]+".gif";
     download.hidden=false;status.textContent="GIF ready · "+(blob.size/1048576).toFixed(1)+" MB";download.click();
   }catch(e){status.textContent=aborted?"Export cancelled.":"Export failed: "+e.message;console.error(e);}
   finally{running=false;cancel.hidden=true;progress.hidden=true;controls.forEach(id=>$(id).disabled=false);refresh();}
 };
})();
