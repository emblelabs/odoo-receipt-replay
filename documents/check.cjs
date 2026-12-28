// Emble Labs. All input rows are fictional. No network, credentials or mail.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const path = require('node:path')
const read = f => fs.readFileSync(path.join(__dirname, f), 'utf8')

// Six records from the saved Odoo exercise. A seventh purchase has no draft.
const bills = [
  ['LAB-P00001','repeated receipt'], ['LAB-P00002','wrong item'],
  ['LAB-P00003',''], ['LAB-P00004','repeated receipt'],
  ['LAB-P00005','wrong item'], ['LAB-P00006','quantity gap']
]

function fixture(bills) {
  const payments = bills.map(([bill],i) => ({
    id: 'T'+(i+1), company:'A', vendor:'V'+(i+1), employee:'E'+(i+1),
    currency:'EUR', cents:4800, bill
  }))
  // T7 appears before T3 on the statement. Same vendor, different cardholder.
  payments.unshift({...payments[2], id:'T7', employee:'E7', bill:null})
  const attachment = (i, file, changes={}) => {
    const {id,bill,...identity} = payments.find(p=>p.id==='T'+i)
    return {...identity,file,...changes}
  }
  const files = [
    attachment(3,'D3'), attachment(6,'D6'), attachment(1,'D1'),
    attachment(1,'D1-copy'), attachment(2,'D2',{cents:2400}),
    attachment(4,'private',{company:'B'})
  ]
  const late = [attachment(7,'D7')]
  // Simulated review decisions. T5 has no approval.
  const approvals = payments.filter(p=>['T4','T7'].includes(p.id))
    .map(p=>({...p, decision:'approved'}))
  return {payments, files, late, approvals, bills}
}

function inspect(data) {
  const {payments,files,bills} = data
  const fields = ['company','vendor','employee','currency','cents']
  const valid = r => fields.every(k=>k==='cents' ? Number.isSafeInteger(r[k]) && r[k]>0 :
    typeof r[k]==='string' && r[k].trim()===r[k] && r[k].length>0)
  if (![...payments,...files].every(valid)) throw Error('Incomplete match key')
  for (const [rows, key] of [[payments,'id'],[files,'file']]) {
    if (rows.some(r=>!r[key]) || new Set(rows.map(r=>r[key])).size!==rows.length)
      throw Error('Missing or repeated ID')
  }
  return payments.map(p=>{
    const same = r=>fields.every(k=>r[k]===p[k])
    const nearby = files.filter(f=>f.company===p.company && f.vendor===p.vendor)
    const loose = nearby.filter(f=>f.currency===p.currency && f.cents===p.cents)
    const own = nearby.filter(f=>f.employee===p.employee)
    const bill = bills.find(b=>b[0]===p.bill)
    if (p.bill!==null && !bill) throw Error('Unknown draft')
    const status = payments.filter(same).length!==1 ? 'ambiguous payment' :
      own.length===0 ? 'missing' : own.length>1 ? 'multiple files' :
      !same(own[0]) ? 'amount or currency differs' : 'identified'
    return {payment:p.id, loose:loose.length===1 ? loose[0].file : null, status,
      file:status==='identified' ? own[0].file : null, bill:p.bill,
      purchasing:bill ? bill[1] || 'no task' : 'no draft'}
  })
}

function recheck(data,before,after) {
  return before.map(row=>{
    const p = data.payments.find(x=>x.id===row.payment)
    const now = after.find(x=>x.payment===row.payment)
    const decisions = data.approvals.filter(a=>a.id===p.id)
    const approved = decisions.length===1 && decisions[0].decision==='approved' &&
      Object.keys(p).every(k=>decisions[0][k]===p[k])
    const reminder = row.status!=='missing' ? 'no draft' :
      now.status!=='missing' ? 'withdraw' : approved ? 'preview only' : 'hold for approval'
    return {...row, latest:now.status, latestFile:now.file, reminder}
  })
}

function run(input) {
  return recheck(input,inspect(input),inspect({...input,files:input.files.concat(input.late)}))
}

function workflow() {
  const nodes = [
    ['Run example', ''],
    ['Fictional statement', fixture+'\nreturn [{json:fixture('+JSON.stringify(bills)+')}]'],
    ['Check files', inspect+'\nconst data=$input.first().json\nreturn [{json:{data,before:inspect(data)}}]'],
    ['Recheck reminders', inspect+'\n'+recheck+'\nconst {data,before}=$input.first().json\n'+
      'const after=inspect({...data,files:data.files.concat(data.late)})\n'+
      'return recheck(data,before,after).map(json=>({json}))']
  ].map(([name,jsCode],i)=>({name,id:'dd3c0126-5523-42bc-a429-3f7bf8457e0'+i,
    type:i?'n8n-nodes-base.code':'n8n-nodes-base.manualTrigger',typeVersion:i?2:1,
    parameters:i?{jsCode}:{},position:[240*i,0]}))
  const connections = Object.fromEntries(nodes.slice(1).map((n,i)=>
    [nodes[i].name,{main:[[{node:n.name,type:'main',index:0}]]}]))
  return {name:'Emble Labs | Missing supplier invoices',id:'EmbleBillCheck29',
    active:false,settings:{executionOrder:'v1'},nodes,connections}
}

if (require.main===module) {
  if (process.argv[2]==='--build') {
    fs.writeFileSync(path.join(__dirname,'workflow.json'),JSON.stringify(workflow(),null,2)+'\n')
  } else {
    const rows = run(fixture(bills))
    assert.deepEqual(JSON.parse(read('workflow.json')),workflow())
    assert.deepEqual(rows,JSON.parse(read('n8n-results.json')))
    assert.deepEqual(rows.map(r=>r.reminder),['withdraw','no draft','no draft',
      'no draft','preview only','hold for approval','no draft'])
    const tab = read('drafts.csv').trim().split(/\r?\n/).slice(1).map(line=>line.split(','))
    assert.deepEqual(tab.map(r=>[r[1],r[10]]),bills)
    assert(tab.every(r=>r[2]==='draft'))
    console.table(rows)
  }
}
module.exports={fixture,bills,run}
