// SPDX-License-Identifier: MIT
pragma solidity 0.8.39;

import {Test} from "forge-std/Test.sol";
import {AuthLot} from "../src/AuthLot.sol";

contract AuthLotTest is Test {
    AuthLot reg;

    address maker = makeAddr("maker");
    address distributor = makeAddr("distributor");
    address pharmacy = makeAddr("pharmacy");
    address regulator = makeAddr("regulator");
    address stranger = makeAddr("stranger");

    bytes32 constant LOT = "L-042";
    bytes32 constant PRODUCT = "SUN-50";
    bytes32 constant DOCS = keccak256("certificate.pdf");
    uint64 constant EXPIRY = 1_900_000_000;

    string fixture;
    bytes32 root;

    function setUp() public {
        vm.warp(1_800_000_000);
        reg = new AuthLot(maker, distributor, pharmacy, regulator);
        fixture = vm.readFile("test/fixture.json");
        root = vm.parseJsonBytes32(fixture, ".root");
    }

    // helpers
    function register() internal {
        vm.prank(maker);
        reg.registerLot(LOT, PRODUCT, 500, EXPIRY, root, DOCS);
    }

    function registerAndStock() internal {
        register();
        accept(pharmacy, ship(maker, pharmacy, 100));
    }

    function approve(address by, address org, bytes32 role) internal {
        vm.prank(by);
        reg.approveMember(org, role);
    }

    function join(address org, bytes32 role) internal {
        approve(maker, org, role);
        approve(distributor, org, role);
        approve(pharmacy, org, role);
    }

    function expectActivateRevert(uint256 i, bytes4 err) internal {
        (bytes32 serial, bytes32 preimage, bytes32[] memory proof) = box(i);
        vm.prank(pharmacy);
        vm.expectRevert(err);
        reg.activateBox(LOT, serial, preimage, proof);
    }

    function box(uint256 i) internal view returns (bytes32 serial, bytes32 preimage, bytes32[] memory proof) {
        string memory n = vm.toString(i);
        serial = vm.parseJsonBytes32Array(fixture, ".serials")[i];
        preimage = vm.parseJsonBytes32Array(fixture, ".preimages")[i];
        proof = vm.parseJsonBytes32Array(fixture, string.concat(".proof", n));
    }

    function activate(uint256 i) internal {
        (bytes32 serial, bytes32 preimage, bytes32[] memory proof) = box(i);
        vm.prank(pharmacy);
        reg.activateBox(LOT, serial, preimage, proof);
    }

    function ship(address from, address to, uint32 qty) internal returns (uint256 id) {
        vm.prank(from);
        id = reg.ship(LOT, to, qty);
    }

    function accept(address by, uint256 id) internal {
        vm.prank(by);
        reg.accept(id);
    }

    function recall(address by) internal {
        vm.prank(by);
        reg.recallLot(LOT, "contamination");
    }

    // registration
    function test_register_storesLotAndGivesStockToMaker() public {
        vm.expectEmit(address(reg));
        emit AuthLot.LotRegistered(LOT, maker, PRODUCT, 500, EXPIRY, root, DOCS);
        register();
        AuthLot.Lot memory lot = reg.getLot(LOT);
        assertEq(lot.manufacturer, maker);
        assertEq(lot.productRef, PRODUCT);
        assertEq(lot.quantity, 500);
        assertEq(lot.expiry, EXPIRY);
        assertEq(lot.merkleRoot, root);
        assertEq(lot.docsHash, DOCS);
        assertFalse(lot.recalled);
        assertEq(reg.balanceOf(LOT, maker), 500);
    }

    function test_register_onlyManufacturer() public {
        address[4] memory others = [distributor, pharmacy, regulator, stranger];
        for (uint256 i; i < others.length; ++i) {
            vm.prank(others[i]);
            vm.expectRevert();
            reg.registerLot(LOT, PRODUCT, 500, EXPIRY, root, DOCS);
        }
    }

    function test_register_cannotOverwriteLot() public {
        register();
        vm.prank(maker);
        vm.expectRevert(AuthLot.LotExists.selector);
        reg.registerLot(LOT, PRODUCT, 9000, EXPIRY, root, DOCS);
    }

    function test_register_rejectsEmptyLot() public {
        vm.startPrank(maker);
        vm.expectRevert(AuthLot.BadQuantity.selector);
        reg.registerLot(LOT, PRODUCT, 0, EXPIRY, root, DOCS);
        vm.expectRevert(AuthLot.BadRoot.selector);
        reg.registerLot(LOT, PRODUCT, 1, EXPIRY, bytes32(0), DOCS);
    }

    function test_roles_noOneCanGrantThemselvesARole() public {
        bytes32 role = reg.MANUFACTURER_ROLE();
        address[5] memory all = [maker, distributor, pharmacy, regulator, stranger];
        for (uint256 i; i < all.length; ++i) {
            vm.prank(all[i]);
            vm.expectRevert();
            reg.grantRole(role, stranger);
        }
        assertFalse(reg.hasRole(role, stranger));
    }

    // membership
    function test_join_needsThreeFounders() public {
        address shop = makeAddr("shop2");
        bytes32 role = reg.PHARMACY_ROLE();
        vm.expectEmit(address(reg));
        emit AuthLot.MemberApproved(shop, role, maker, 1);
        approve(maker, shop, role);
        approve(regulator, shop, role);
        assertFalse(reg.hasRole(role, shop));
        vm.expectEmit(address(reg));
        emit AuthLot.MemberJoined(shop, role);
        approve(distributor, shop, role);
        assertTrue(reg.hasRole(role, shop));
    }

    function test_join_noDoubleVote() public {
        address shop = makeAddr("shop2");
        bytes32 role = reg.PHARMACY_ROLE();
        approve(maker, shop, role);
        vm.prank(maker);
        vm.expectRevert(AuthLot.AlreadyVoted.selector);
        reg.approveMember(shop, role);
        approve(distributor, shop, role);
        assertFalse(reg.hasRole(role, shop));
    }

    function test_join_onlyFoundersVote() public {
        address newMaker = makeAddr("maker2");
        join(newMaker, reg.MANUFACTURER_ROLE());
        bytes32 role = reg.PHARMACY_ROLE();
        address[2] memory others = [stranger, newMaker]; // a member admitted later has no vote
        for (uint256 i; i < others.length; ++i) {
            vm.prank(others[i]);
            vm.expectRevert();
            reg.approveMember(stranger, role);
        }
    }

    function test_join_oneRolePerOrganisation() public {
        bytes32 role = reg.PHARMACY_ROLE();
        vm.prank(distributor);
        vm.expectRevert(AuthLot.AlreadyMember.selector);
        reg.approveMember(maker, role);
        address org = makeAddr("org");
        join(org, reg.DISTRIBUTOR_ROLE());
        vm.prank(regulator);
        vm.expectRevert(AuthLot.AlreadyMember.selector);
        reg.approveMember(org, role);
    }

    function test_join_onlyTradeRoles() public {
        bytes32[3] memory bad = [reg.REGULATOR_ROLE(), reg.FOUNDER_ROLE(), bytes32(0)];
        for (uint256 i; i < bad.length; ++i) {
            vm.prank(maker);
            vm.expectRevert(AuthLot.BadRole.selector);
            reg.approveMember(stranger, bad[i]);
        }
    }

    function test_join_severalMembersOfEachRoleCanTrade() public {
        address maker2 = makeAddr("maker2");
        address distributor2 = makeAddr("distributor2");
        address pharmacy2 = makeAddr("pharmacy2");
        join(maker2, reg.MANUFACTURER_ROLE());
        join(distributor2, reg.DISTRIBUTOR_ROLE());
        join(pharmacy2, reg.PHARMACY_ROLE());
        vm.prank(maker2);
        reg.registerLot(LOT, PRODUCT, 50, EXPIRY, root, DOCS);
        accept(distributor2, ship(maker2, distributor2, 50));
        accept(pharmacy2, ship(distributor2, pharmacy2, 20));
        assertEq(reg.balanceOf(LOT, pharmacy2), 20);
        (bytes32 serial, bytes32 preimage, bytes32[] memory proof) = box(0);
        vm.prank(pharmacy2);
        reg.activateBox(LOT, serial, preimage, proof);
    }

    function test_foundersMustBeFourDifferentAddresses() public {
        vm.expectRevert(AuthLot.AlreadyMember.selector);
        new AuthLot(maker, maker, pharmacy, regulator);
    }

    // boxes can only be activated within what pharmacies received
    function test_activate_refusedUntilAPharmacyAccepts() public {
        register();
        accept(distributor, ship(maker, distributor, 500));
        expectActivateRevert(0, AuthLot.NoPharmacyStock.selector);
        uint256 id = ship(distributor, pharmacy, 100); // in transit, not accepted
        expectActivateRevert(0, AuthLot.NoPharmacyStock.selector);
        accept(pharmacy, id);
        activate(0);
    }

    function test_activate_neverMoreThanPharmaciesAccepted() public {
        register();
        accept(pharmacy, ship(maker, pharmacy, 2));
        activate(0);
        activate(1);
        expectActivateRevert(2, AuthLot.NoPharmacyStock.selector);
        assertEq(reg.activatedCount(LOT), 2);
        assertEq(reg.pharmacyAccepted(LOT), 2);
        accept(pharmacy, ship(maker, pharmacy, 1));
        activate(2);
    }

    function test_custody_pharmaciesCannotShip() public {
        // otherwise two pharmacies could pass the same boxes back and forth and inflate the count
        address pharmacy2 = makeAddr("pharmacy2");
        join(pharmacy2, reg.PHARMACY_ROLE());
        registerAndStock();
        vm.prank(pharmacy);
        vm.expectRevert(AuthLot.NotAllowed.selector);
        reg.ship(LOT, pharmacy2, 100);
    }

    // custody and quantities
    function test_custody_movesStockOnlyOnAcceptance() public {
        register();
        vm.expectEmit(address(reg));
        emit AuthLot.Shipped(1, LOT, maker, distributor, 200);
        uint256 id = ship(maker, distributor, 200);
        assertEq(reg.balanceOf(LOT, maker), 300);
        assertEq(reg.balanceOf(LOT, distributor), 0);

        vm.expectEmit(address(reg));
        emit AuthLot.Accepted(1, LOT, distributor, 200);
        accept(distributor, id);
        assertEq(reg.balanceOf(LOT, distributor), 200);

        accept(pharmacy, ship(distributor, pharmacy, 100));
        assertEq(reg.balanceOf(LOT, distributor), 100);
        assertEq(reg.balanceOf(LOT, pharmacy), 100);
    }

    function test_custody_cannotShipMoreThanHeld() public {
        register();
        ship(maker, distributor, 400);
        vm.prank(maker);
        vm.expectRevert(AuthLot.BadQuantity.selector);
        reg.ship(LOT, distributor, 101);
    }

    function test_custody_cannotShipStockNotYetAccepted() public {
        register();
        ship(maker, distributor, 200);
        vm.prank(distributor);
        vm.expectRevert(AuthLot.BadQuantity.selector);
        reg.ship(LOT, pharmacy, 1);
    }

    function test_custody_onlyReceiverAcceptsAndOnlyOnce() public {
        register();
        uint256 id = ship(maker, distributor, 200);
        vm.prank(pharmacy);
        vm.expectRevert(AuthLot.NotReceiver.selector);
        reg.accept(id);
        accept(distributor, id);
        vm.prank(distributor);
        vm.expectRevert(AuthLot.NotReceiver.selector);
        reg.accept(id);
        assertEq(reg.balanceOf(LOT, distributor), 200);
    }

    function test_custody_shipsOnlyToDistributorOrPharmacy() public {
        register();
        address[2] memory bad = [stranger, regulator];
        for (uint256 i; i < bad.length; ++i) {
            vm.prank(maker);
            vm.expectRevert(AuthLot.BadReceiver.selector);
            reg.ship(LOT, bad[i], 1);
        }
    }

    // activation
    function test_activate_everyBoxOfTheLibraryTree() public {
        registerAndStock();
        for (uint256 i; i < 5; ++i) {
            (bytes32 serial,,) = box(i);
            assertEq(reg.activatedAt(LOT, serial), 0);
            activate(i);
            assertEq(reg.activatedAt(LOT, serial), block.timestamp);
        }
    }

    function test_activate_emitsEvent() public {
        registerAndStock();
        (bytes32 serial,,) = box(0);
        vm.expectEmit(address(reg));
        emit AuthLot.BoxActivated(LOT, serial, uint64(block.timestamp));
        activate(0);
    }

    function test_activate_onlyOnce() public {
        registerAndStock();
        activate(0);
        (bytes32 serial, bytes32 preimage, bytes32[] memory proof) = box(0);
        uint256 first = block.timestamp;
        vm.warp(first + 1 days);
        vm.prank(pharmacy);
        vm.expectRevert(AuthLot.AlreadyActivated.selector);
        reg.activateBox(LOT, serial, preimage, proof);
        assertEq(reg.activatedAt(LOT, serial), first);
    }

    function test_activate_onlyPharmacyNetwork() public {
        register();
        (bytes32 serial, bytes32 preimage, bytes32[] memory proof) = box(0);
        vm.prank(maker);
        vm.expectRevert();
        reg.activateBox(LOT, serial, preimage, proof);
    }

    function test_activate_rejectsBadProofs() public {
        register();
        (bytes32 serial, bytes32 preimage, bytes32[] memory proof) = box(0);
        (bytes32 otherSerial, bytes32 otherPreimage, bytes32[] memory otherProof) = box(1);
        vm.startPrank(pharmacy);
        vm.expectRevert(AuthLot.BadProof.selector); // wrong secret
        reg.activateBox(LOT, serial, otherPreimage, proof);
        vm.expectRevert(AuthLot.BadProof.selector); // secret moved to another serial
        reg.activateBox(LOT, otherSerial, preimage, proof);
        vm.expectRevert(AuthLot.BadProof.selector); // another box's proof
        reg.activateBox(LOT, serial, preimage, otherProof);
        // the database holds hash(preimage); replaying that hash must not work
        vm.expectRevert(AuthLot.BadProof.selector);
        reg.activateBox(LOT, serial, keccak256(abi.encodePacked(preimage)), proof);
    }

    function test_activate_proofDoesNotWorkOnAnotherLot() public {
        register();
        vm.prank(maker);
        reg.registerLot("L-099", PRODUCT, 500, EXPIRY, root, DOCS);
        (bytes32 serial, bytes32 preimage, bytes32[] memory proof) = box(0);
        vm.prank(pharmacy);
        vm.expectRevert(AuthLot.BadProof.selector);
        reg.activateBox("L-099", serial, preimage, proof);
    }

    function test_unknownLot() public {
        vm.prank(pharmacy);
        vm.expectRevert(AuthLot.UnknownLot.selector);
        reg.activateBox(LOT, "x", "y", new bytes32[](0));
        vm.expectRevert(AuthLot.UnknownLot.selector);
        reg.getLot(LOT);
    }

    // recall
    function test_recall_byMakerOrRegulator() public {
        register();
        vm.expectEmit(address(reg));
        emit AuthLot.LotRecalled(LOT, regulator, "contamination");
        recall(regulator);
        assertTrue(reg.getLot(LOT).recalled);

        vm.startPrank(maker);
        reg.registerLot("L-099", PRODUCT, 1, EXPIRY, root, DOCS);
        reg.recallLot("L-099", "label error");
        assertTrue(reg.getLot("L-099").recalled);
    }

    function test_recall_refusedToOthers() public {
        register();
        address[3] memory others = [distributor, pharmacy, stranger];
        for (uint256 i; i < others.length; ++i) {
            vm.prank(others[i]);
            vm.expectRevert(AuthLot.NotAllowed.selector);
            reg.recallLot(LOT, "no");
        }
    }

    function test_recall_blocksShippingAndActivation() public {
        register();
        recall(maker);
        vm.prank(maker);
        vm.expectRevert(AuthLot.Recalled.selector);
        reg.ship(LOT, distributor, 1);
        (bytes32 serial, bytes32 preimage, bytes32[] memory proof) = box(0);
        vm.prank(pharmacy);
        vm.expectRevert(AuthLot.Recalled.selector);
        reg.activateBox(LOT, serial, preimage, proof);
    }

    // expiry
    function test_expiry_lastSecondStillValid() public {
        registerAndStock();
        vm.warp(EXPIRY);
        activate(0);
    }

    function test_expiry_blocksShippingAndActivation() public {
        register();
        vm.warp(EXPIRY + 1);
        vm.prank(maker);
        vm.expectRevert(AuthLot.Expired.selector);
        reg.ship(LOT, distributor, 1);
        (bytes32 serial, bytes32 preimage, bytes32[] memory proof) = box(0);
        vm.prank(pharmacy);
        vm.expectRevert(AuthLot.Expired.selector);
        reg.activateBox(LOT, serial, preimage, proof);
    }
}
