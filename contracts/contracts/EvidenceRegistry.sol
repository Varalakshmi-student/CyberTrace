// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title EvidenceRegistry
/// @notice Stores ONLY SHA-256 hashes of evidence (never the evidence itself), so later tampering can be detected
///         by re-hashing the off-chain evidence and comparing with the hash stored here.
contract EvidenceRegistry {
    struct Record {
        bytes32 evidenceHash;
        address submitter;
        uint256 timestamp;
    }

    Record[] private records;
    mapping(bytes32 => bool) private stored;

    event EvidenceStored(uint256 indexed index, bytes32 indexed evidenceHash, address indexed submitter, uint256 timestamp);

    function storeEvidence(bytes32 evidenceHash) external returns (uint256 index) {
        require(evidenceHash != bytes32(0), "Empty hash");
        require(!stored[evidenceHash], "Hash already stored");
        stored[evidenceHash] = true;
        records.push(Record(evidenceHash, msg.sender, block.timestamp));
        index = records.length - 1;
        emit EvidenceStored(index, evidenceHash, msg.sender, block.timestamp);
    }

    function count() external view returns (uint256) {
        return records.length;
    }

    function getRecord(uint256 index) external view returns (bytes32, address, uint256) {
        require(index < records.length, "No such record");
        Record storage r = records[index];
        return (r.evidenceHash, r.submitter, r.timestamp);
    }

    /// @notice True if this exact hash was stored. A changed evidence file gives a different hash and returns false.
    function verify(bytes32 evidenceHash) external view returns (bool) {
        return stored[evidenceHash];
    }
}
