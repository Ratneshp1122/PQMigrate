import {build} from 'esbuild'
import assert from 'node:assert/strict'
import React from 'react'
import {renderToStaticMarkup} from 'react-dom/server'
import {writeFile,unlink} from 'node:fs/promises'
const result=await build({entryPoints:['src/components/EvidenceGraph.tsx'],bundle:true,packages:'external',format:'esm',write:false,jsx:'automatic'})
const file='./.graph-test-'+process.pid+'.mjs'
await writeFile(file,result.outputFiles[0].contents,{flag:'wx'})
try {
 const {default:Graph,neighbors}=await import(file)
 const edges=Array.from({length:350},(_,i)=>({source:'file'+i,relation:'links',target:'site'+i}))
 assert.equal(neighbors(edges,'site349','FILE349').length,1)
 assert.equal(neighbors(edges,'file0','site2').length,0)
 assert.equal(neighbors(edges,'','links').length,350)
 assert.match(renderToStaticMarkup(React.createElement(Graph,{edges})),/350 relationships/)
 console.log('Graph filtering, navigation data and rendering passed')
} finally {await unlink(file)}
