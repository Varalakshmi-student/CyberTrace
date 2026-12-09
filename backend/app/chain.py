"""Evidence integrity: SHA-256 hashes go to a blockchain; raw evidence stays in the database.
HardhatChain = Solidity EvidenceRegistry on a local Hardhat node (used when the node is running).
LocalChain   = hash chain in the database (automatic fallback)."""
import hashlib, json, os, time
from .config import CFG

def canonical(obj): return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
def sha256_hex(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()

class LocalChain:
    name = "local"
    def __init__(self, db): self.db = db
    def label(self): return "local"
    def info(self): return {"backend": "Local hash chain (database)", "detail": "Start the Hardhat node to use the Solidity contract."}
    def _bh(self, idx, ts, prev, h): return sha256_hex(f"{idx}|{ts}|{prev}|{h}")
    def store(self, h):
        last = self.db.one("SELECT idx, hash FROM blocks ORDER BY idx DESC LIMIT 1")
        idx = (last["idx"] + 1) if last else 0; prev = last["hash"] if last else "0" * 64; ts = int(time.time())
        self.db.run("INSERT INTO blocks(idx,ts,prev,evidence_hash,hash) VALUES(?,?,?,?,?)", (idx, ts, prev, h, self._bh(idx, ts, prev, h)))
        return {"index": idx, "tx": None}
    def get(self, idx):
        """-> (evidence_hash, ok_link) or None"""
        b = self.db.one("SELECT * FROM blocks WHERE idx=?", (idx,))
        if not b: return None
        prev = self.db.one("SELECT hash FROM blocks WHERE idx=?", (idx - 1,)) if idx > 0 else None
        link = b["hash"] == self._bh(b["idx"], b["ts"], b["prev"], b["evidence_hash"]) and (idx == 0 or (prev and prev["hash"] == b["prev"]))
        return b["evidence_hash"], bool(link)

class HardhatChain:
    name = "hardhat"
    def __init__(self, w3, contract, address):
        self.w3, self.c, self.address = w3, contract, address
    def label(self): return f"hardhat:{self.address}"
    def info(self):
        return {"backend": "Solidity smart contract on local Hardhat blockchain", "detail": f"EvidenceRegistry at {self.address}",
                "block": self.w3.eth.block_number, "records": self.c.functions.count().call()}
    def store(self, h):
        tx = self.c.functions.storeEvidence(bytes.fromhex(h)).transact({"from": self.w3.eth.accounts[0]})
        rc = self.w3.eth.wait_for_transaction_receipt(tx, timeout=30)
        return {"index": self.c.functions.count().call() - 1, "tx": rc["transactionHash"].hex().removeprefix("0x")}
    def get(self, idx):
        if idx >= self.c.functions.count().call(): return None
        h, _sub, _ts = self.c.functions.getRecord(idx).call()
        return h.hex().removeprefix("0x"), True

def pick_chain(db):
    """Use the Hardhat contract if a node is reachable and the contract is deployed, else the local chain."""
    try:
        from web3 import Web3
        dep = json.load(open(CFG.DEPLOYMENT))
        w3 = Web3(Web3.HTTPProvider(CFG.RPC_URL, request_kwargs={"timeout": 3}))
        if w3.is_connected():
            addr = Web3.to_checksum_address(dep["address"])
            if len(w3.eth.get_code(addr)) > 2:
                return HardhatChain(w3, w3.eth.contract(address=addr, abi=dep["abi"]), addr)
    except Exception:
        pass
    return LocalChain(db)
