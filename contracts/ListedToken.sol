// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;
/// Test 12: the approved list sits in the contract, so every node checks it when it runs the block. Not for production.
contract ListedToken {
    address public immutable operator; uint256 public totalSupply;
    mapping(address => uint256) public balanceOf; mapping(address => bool) public approved;
    event Transfer(address indexed from, address indexed to, uint256 value);
    error NotApproved(address who); error NotOperator(); error Short();
    constructor() { operator = msg.sender; approved[msg.sender] = true; }
    function setApproved(address who, bool ok) external { if (msg.sender != operator) revert NotOperator(); approved[who] = ok; }
    function mint(address to, uint256 v) external { if (msg.sender != operator) revert NotOperator(); totalSupply += v; balanceOf[to] += v; emit Transfer(address(0), to, v); }
    function transfer(address to, uint256 v) external returns (bool) {
        if (!approved[msg.sender]) revert NotApproved(msg.sender); if (!approved[to]) revert NotApproved(to);
        if (balanceOf[msg.sender] < v) revert Short();
        balanceOf[msg.sender] -= v; balanceOf[to] += v; emit Transfer(msg.sender, to, v); return true; }
}
