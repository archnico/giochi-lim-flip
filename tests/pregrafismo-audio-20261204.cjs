const vm=require('vm'),fs=require('fs'),assert=require('assert');
let created=0,clock=10000,instances=[];
function Audio(){created++;instances.push(this);this.paused=true;this.ended=false;this.events={}}
Audio.prototype.addEventListener=function(n,fn){this.events[n]=fn};
Audio.prototype.play=function(){this.paused=false;this.ended=false;return Promise.resolve()};
Audio.prototype.pause=function(){this.paused=true};
let document={documentElement:{getAttribute:()=> 'pregrafismo'},hidden:false,readyState:'loading',addEventListener(){}};
let window={Audio,localStorage:{getItem:()=>null,setItem(){}},addEventListener(){}};
vm.runInNewContext(fs.readFileSync(require('path').join(__dirname,'../diego-audio-v2.js'),'utf8'),{window,document,Date:{now:()=>clock}});
let a=window.DiegoAudio;
assert(a.play('successo')); assert(!a.play('stella')); clock+=1000;
assert(!a.play('stella')); instances[0].ended=true; assert(a.play('stella')); assert.equal(created,1);
a.setEnabled(false);assert(instances[0].paused);assert(!a.play('bravo'));
a.setEnabled(true);clock+=1000;assert(a.play('bravo'));instances[0].events.error();clock+=1000;
assert(a.play('successo'));assert.equal(created,2);a.stop();
console.log('PASS audio: unico decoder, no overlap, mute e recupero dopo errore');
