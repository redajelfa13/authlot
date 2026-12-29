// SPDX-License-Identifier: MIT
pragma solidity 0.8.39;

import {AccessControl} from "@openzeppelin/contracts/access/AccessControl.sol";
import {MerkleProof} from "@openzeppelin/contracts/utils/cryptography/MerkleProof.sol";

/// @title AuthLot: shared register of parapharmacy lots, their custody and their boxes
/// @notice No personal data is stored. Nobody holds the admin role: new organisations join by a vote of the founders.
contract AuthLot is AccessControl {
    bytes32 public constant MANUFACTURER_ROLE = keccak256("MANUFACTURER");
    bytes32 public constant DISTRIBUTOR_ROLE = keccak256("DISTRIBUTOR");
    bytes32 public constant PHARMACY_ROLE = keccak256("PHARMACY");
    bytes32 public constant REGULATOR_ROLE = keccak256("REGULATOR");
    bytes32 public constant FOUNDER_ROLE = keccak256("FOUNDER");
    uint256 public constant APPROVALS_NEEDED = 3; // of the 4 founders

    struct Lot {
        address manufacturer;
        uint32 quantity;
        uint64 expiry; // last valid second
        bool recalled;
        bytes32 productRef;
        bytes32 merkleRoot;
        bytes32 docsHash;
    }

    struct Shipment {
        bytes32 lotId;
        address to;
        uint32 quantity;
    }

    mapping(bytes32 lotId => Lot) private lots;
    mapping(bytes32 lotId => mapping(address holder => uint32)) public balanceOf;
    mapping(bytes32 lotId => mapping(bytes32 serial => uint64)) public activatedAt;
    mapping(uint256 id => Shipment) public shipments;
    uint256 public shipmentCount;
    mapping(bytes32 lotId => uint32) public pharmacyAccepted;
    mapping(bytes32 lotId => uint32) public activatedCount;
    mapping(address org => mapping(bytes32 role => uint256)) public approvals;
    mapping(address org => mapping(bytes32 role => mapping(address founder => bool))) private voted;
    mapping(address org => bool) private isMember;

    error LotExists();
    error UnknownLot();
    error BadQuantity();
    error BadRoot();
    error BadReceiver();
    error NotReceiver();
    error NotAllowed();
    error Recalled();
    error Expired();
    error AlreadyActivated();
    error BadProof();
    error AlreadyVoted();
    error AlreadyMember();
    error BadRole();
    error NoPharmacyStock();

    event MemberApproved(address indexed org, bytes32 indexed role, address by, uint256 approvals);
    event MemberJoined(address indexed org, bytes32 indexed role);

    event LotRegistered(
        bytes32 indexed lotId,
        address indexed manufacturer,
        bytes32 productRef,
        uint32 quantity,
        uint64 expiry,
        bytes32 merkleRoot,
        bytes32 docsHash
    );
    event Shipped(uint256 indexed shipmentId, bytes32 indexed lotId, address from, address to, uint32 quantity);
    event Accepted(uint256 indexed shipmentId, bytes32 indexed lotId, address by, uint32 quantity);
    event BoxActivated(bytes32 indexed lotId, bytes32 indexed serial, uint64 activatedOn);
    event LotRecalled(bytes32 indexed lotId, address by, string reason);

    constructor(address manufacturer, address distributor, address pharmacy, address regulator) {
        _found(manufacturer, MANUFACTURER_ROLE);
        _found(distributor, DISTRIBUTOR_ROLE);
        _found(pharmacy, PHARMACY_ROLE);
        _found(regulator, REGULATOR_ROLE);
    }

    /// @notice One founder's approval of a new organisation. The third one admits it.
    function approveMember(address org, bytes32 role) external onlyRole(FOUNDER_ROLE) {
        if (role != MANUFACTURER_ROLE && role != DISTRIBUTOR_ROLE && role != PHARMACY_ROLE) revert BadRole();
        if (org == address(0) || isMember[org]) revert AlreadyMember();
        if (voted[org][role][msg.sender]) revert AlreadyVoted();
        voted[org][role][msg.sender] = true;
        uint256 count = ++approvals[org][role];
        emit MemberApproved(org, role, msg.sender, count);
        if (count == APPROVALS_NEEDED) {
            isMember[org] = true;
            _grantRole(role, org);
            emit MemberJoined(org, role);
        }
    }

    function _found(address org, bytes32 role) private {
        if (isMember[org]) revert AlreadyMember(); // 3 of 4 means nothing if founders repeat
        isMember[org] = true;
        _grantRole(role, org);
        _grantRole(FOUNDER_ROLE, org);
    }

    function registerLot(
        bytes32 lotId,
        bytes32 productRef,
        uint32 quantity,
        uint64 expiry,
        bytes32 merkleRoot,
        bytes32 docsHash
    ) external onlyRole(MANUFACTURER_ROLE) {
        if (lots[lotId].manufacturer != address(0)) revert LotExists();
        if (quantity == 0) revert BadQuantity();
        if (merkleRoot == 0) revert BadRoot();
        lots[lotId] = Lot(msg.sender, quantity, expiry, false, productRef, merkleRoot, docsHash);
        balanceOf[lotId][msg.sender] = quantity;
        emit LotRegistered(lotId, msg.sender, productRef, quantity, expiry, merkleRoot, docsHash);
    }

    function getLot(bytes32 lotId) public view returns (Lot memory) {
        if (lots[lotId].manufacturer == address(0)) revert UnknownLot();
        return lots[lotId];
    }

    /// @notice Step 1 of a transfer. The quantity leaves the sender's stock at once.
    // shortcut: a shipment can't be cancelled or refused; add that when returns are in scope.
    function ship(bytes32 lotId, address to, uint32 quantity) external returns (uint256 id) {
        _checkSellable(getLot(lotId));
        // pharmacies are the end of the chain, so pharmacyAccepted counts each box once
        if (!hasRole(MANUFACTURER_ROLE, msg.sender) && !hasRole(DISTRIBUTOR_ROLE, msg.sender)) revert NotAllowed();
        if (!hasRole(DISTRIBUTOR_ROLE, to) && !hasRole(PHARMACY_ROLE, to)) revert BadReceiver();
        uint32 held = balanceOf[lotId][msg.sender];
        if (quantity == 0 || quantity > held) revert BadQuantity();
        balanceOf[lotId][msg.sender] = held - quantity;
        id = ++shipmentCount;
        shipments[id] = Shipment(lotId, to, quantity);
        emit Shipped(id, lotId, msg.sender, to, quantity);
    }

    /// @notice Step 2: only the receiver can add the quantity to its stock.
    function accept(uint256 id) external {
        Shipment memory s = shipments[id];
        if (s.to != msg.sender) revert NotReceiver();
        delete shipments[id];
        balanceOf[s.lotId][msg.sender] += s.quantity;
        if (hasRole(PHARMACY_ROLE, msg.sender)) pharmacyAccepted[s.lotId] += s.quantity;
        emit Accepted(id, s.lotId, msg.sender, s.quantity);
    }

    /// @notice Marks a box as used, exactly once.
    /// @param preimage derived from the scratch code. Only its hash is stored off chain,
    /// so a copy of the database is not enough to activate a box.
    function activateBox(bytes32 lotId, bytes32 serial, bytes32 preimage, bytes32[] calldata proof)
        external
        onlyRole(PHARMACY_ROLE)
    {
        Lot memory lot = getLot(lotId);
        _checkSellable(lot);
        // leaf format of OpenZeppelin's StandardMerkleTree
        bytes32 commitment = keccak256(abi.encodePacked(preimage));
        bytes32 leaf = keccak256(bytes.concat(keccak256(abi.encode(lotId, serial, commitment))));
        if (!MerkleProof.verifyCalldata(proof, lot.merkleRoot, leaf)) revert BadProof();
        if (activatedAt[lotId][serial] != 0) revert AlreadyActivated();
        if (activatedCount[lotId] >= pharmacyAccepted[lotId]) revert NoPharmacyStock();
        activatedCount[lotId]++;
        activatedAt[lotId][serial] = uint64(block.timestamp);
        emit BoxActivated(lotId, serial, uint64(block.timestamp));
    }

    function recallLot(bytes32 lotId, string calldata reason) external {
        Lot memory lot = getLot(lotId);
        if (msg.sender != lot.manufacturer && !hasRole(REGULATOR_ROLE, msg.sender)) revert NotAllowed();
        if (lot.recalled) revert Recalled();
        lots[lotId].recalled = true;
        emit LotRecalled(lotId, msg.sender, reason);
    }

    function _checkSellable(Lot memory lot) private view {
        if (lot.recalled) revert Recalled();
        if (block.timestamp > lot.expiry) revert Expired();
    }
}
