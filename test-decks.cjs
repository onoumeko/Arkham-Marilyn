/* Usage: node test-decks.cjs <game/assets> [DevKit output JSON] */
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const assets = path.resolve(process.argv[2])
require(path.join(assets,'build-engine/engine.js'))
const load = file => JSON.parse(fs.readFileSync(file,'utf8'))
const build = name => load(path.join(assets,'build-data',name+'-zh-cn.json'))
const js = JSON.stringify
async function check(){
  const b=globalThis.BuildEngine, c=build('cards'), m=build('metadata')
  const file=process.argv[3]
  const rows=file ? load(file).workshop : load(path.join(__dirname,'visual-mods/marilyn/manifest.json')).cards.filter(x=>x.catalog&&x.front).map(x=>({...x.front,...x.build}))
  const signatures=rows.filter(x=>/^:marilyn:00[4-7]$/.test(x.code))
  assert.equal(signatures.length,4)
  m.data.cycle.push({code:'mods',name:'Mod',real_name:'Mod',position:999})
  for(const code of new Set(rows.map(c=>c.pack_code))){
    if(!m.data.pack.some(p=>p.code===code))m.data.pack.push({code,name:code,real_name:code,cycle_code:'mods',position:900+m.data.pack.length,type:'promo',chapter:1,size:1})
  }
  c.data.all_card.push(...rows)
  await b.init(js(build('version')),js(m),js(c),'zh-cn')

 assert.deepEqual(JSON.parse(b.investigators()).filter(x=>x.code.startsWith(':marilyn:')).map(x=>x.code),[':marilyn:041'])
 const id=':marilyn:041', result=[]
 for(const sig of signatures){
    const info=JSON.parse(b.decks.createInit(id))
    const refs=info.sets.find(g=>g.id==='requiredCards'&&g.selected).cards.filter(x=>x.code===':marilyn:003')
    assert.equal(refs.length,1)
    assert.equal(refs[0].type_code,'冒险卡')
    assert.deepEqual(info.options[0].option_select.map(x=>x.name),['盛装出席','妖异魅力','私密信件','桃色交易'])
    assert.equal(refs[0].quantity,1)
    const ref=rows.find(x=>x.code===':marilyn:003')
    assert.ok(ref.permanent&&ref.double_sided&&ref.text.includes('献身者')&&ref.back_text.includes('桃色交易'))
    assert.equal(info.options[0].option_select.length,4)
    b.decks.createSelection('option_selected',sig.code)
    const d=JSON.parse(await b.decks.create())
    assert.deepEqual(d.slots,{'01000':1,':marilyn:002':1,':marilyn:003':1})
    const pool=JSON.parse(b.access(js(d),'slots'))
    const base=pool.filter(x=>!x.customization_options&&x.xp===0&&x.faction_code==='mystic'&&!x.subtype_code&&x.deck_limit===2&&!x.faction2_code&&!x.exceptional&&!x.myriad&&['asset','event','skill'].includes(x.type_code)&&x.code.startsWith('0')).slice(0,16)
    const extra=base.pop()
    for(const x of base)b.decks.quantity(d.id,x.code,2,2,'slots','set')
    const v=JSON.parse(b.decks.view(d.id))
    d.slots=Object.fromEntries(v.slots.map(x=>[x.code,x.quantity]))
    assert.equal(v.slots.filter(x=>x.code===':marilyn:003').length,1)
    const missingRef={...d,slots:{...d.slots}}
    delete missingRef.slots[':marilyn:003']
    assert.ok(!JSON.parse(b.validate(js(missingRef))).valid)
    assert.equal(v.slots.find(x=>x.code===':marilyn:003').type_code,'冒险卡')
    assert.ok(ref.text.includes('看背面'))
    assert.ok(v.validation.valid,js(v.validation))
    assert.equal(Object.values(d.slots).reduce((s,v)=>s+v,0),33)
    assert.equal(JSON.parse(d.meta).option_selected,sig.code)
    assert.equal(pool.filter(x=>signatures.some(y=>y.code===x.code)).length,0)
    for(const diff of [-1,1]){const slots={...d.slots};if(diff<0)slots[base[0].code]=1;else slots[extra.code]=1;assert.ok(!JSON.parse(b.validate(js({...d,slots}))).valid)}
    const missing={...d,meta:'{}'}
    assert.ok(!JSON.parse(b.validate(js(missing))).valid)
    const guardians=pool.filter(x=>!x.customization_options&&x.xp===0&&x.faction_code==='guardian'&&!x.subtype_code&&x.deck_limit===2&&!x.faction2_code&&!x.exceptional&&!x.myriad&&['asset','event','skill'].includes(x.type_code)&&x.code.startsWith('0')).slice(0,5)
    for(const count of [8,9]){
      const slots={...d.slots}
      for(let k=0;k<count;k++){
        const j=Math.floor(k/2)
        if(!--slots[base[j].code])delete slots[base[j].code]
        slots[guardians[j].code]=(slots[guardians[j].code]||0)+1
      }
      assert.equal(JSON.parse(b.validate(js({...d,slots}))).valid,count===8)
    }
    result.push(d)
 }
 console.log("PASS: one investigator, four selections, 30 cards, required reference")
 if(process.argv[4])fs.writeFileSync(process.argv[4],js(result))
 }
check().then(()=>process.exit(0)).catch(e=>{console.error(e);process.exit(1)})
