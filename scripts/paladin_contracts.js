// Compiles Noto, NotoFactory and a proxy from LFDT-Paladin/paladin commit ad0c206 (the commit of the image used).
// PALADIN_SOLIDITY = path to its solidity/ folder, with a trailing slash. Needs solc 0.8.27 and the OpenZeppelin packages.
const solc=require('solc'),fs=require('fs'),path=require('path');const R=process.env.PALADIN_SOLIDITY;
const imp=p=>{for(const b of [R,__dirname+'/node_modules/'])if(fs.existsSync(b+p))return{contents:fs.readFileSync(b+p,'utf8')};return{error:'nf '+p}};
const S={};for(const f of ['contracts/domains/noto/Noto.sol','contracts/domains/noto/NotoFactory.sol'])S[f]={content:fs.readFileSync(R+f,'utf8')};S['P.sol']={content:'pragma solidity ^0.8.20; import {ERC1967Proxy} from "@openzeppelin/contracts/proxy/ERC1967/ERC1967Proxy.sol"; contract P is ERC1967Proxy { constructor(address a, bytes memory b) ERC1967Proxy(a,b) {} }'};
const o=JSON.parse(solc.compile(JSON.stringify({language:'Solidity',sources:S,settings:{evmVersion:'shanghai',viaIR:true,optimizer:{enabled:true,runs:200},outputSelection:{'*':{'*':['evm.bytecode.object']}}}}),{import:imp}));
const e=(o.errors||[]).filter(x=>x.severity=='error');if(e.length){console.log(e.map(x=>x.formattedMessage).join('\n').slice(0,900));process.exit(1)}
fs.writeFileSync('out.json',JSON.stringify({noto:'0x'+o.contracts['contracts/domains/noto/Noto.sol'].Noto.evm.bytecode.object,factory:'0x'+o.contracts['contracts/domains/noto/NotoFactory.sol'].NotoFactory.evm.bytecode.object,proxy:'0x'+o.contracts['P.sol'].P.evm.bytecode.object}));console.log('ok',fs.statSync('out.json').size)
