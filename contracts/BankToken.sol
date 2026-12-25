// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;
/// Test token for the portability check. Not for production.
contract BankToken {
    string public constant name = "Test Deposit"; uint8 public constant decimals = 2;
    address public immutable issuer; uint256 public totalSupply;
    mapping(address => uint256) public balanceOf; mapping(address => bool) public frozen;
    event Transfer(address indexed from, address indexed to, uint256 value);
    error Frozen(address who); error NotIssuer(); error Short();
    constructor() { issuer = msg.sender; }
    function mint(address to, uint256 v) external { if (msg.sender != issuer) revert NotIssuer(); totalSupply += v; balanceOf[to] += v; emit Transfer(address(0), to, v); }
    function setFrozen(address who, bool f) external { if (msg.sender != issuer) revert NotIssuer(); frozen[who] = f; }
    function transfer(address to, uint256 v) external returns (bool) {
        if (frozen[msg.sender]) revert Frozen(msg.sender); if (balanceOf[msg.sender] < v) revert Short();
        balanceOf[msg.sender] -= v; balanceOf[to] += v; emit Transfer(msg.sender, to, v); return true; }
}
