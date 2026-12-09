const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("EvidenceRegistry", function () {
  let reg;
  const h = (s) => ethers.sha256(ethers.toUtf8Bytes(s));

  beforeEach(async () => {
    const F = await ethers.getContractFactory("EvidenceRegistry");
    reg = await F.deploy();
    await reg.waitForDeployment();
  });

  it("stores a hash and returns it", async () => {
    await reg.storeEvidence(h("evidence-1"));
    expect(await reg.count()).to.equal(1n);
    const [stored, submitter] = await reg.getRecord(0);
    expect(stored).to.equal(h("evidence-1"));
    expect(submitter).to.properAddress;
  });

  it("verifies exact evidence and rejects changed evidence", async () => {
    await reg.storeEvidence(h("original text"));
    expect(await reg.verify(h("original text"))).to.equal(true);
    expect(await reg.verify(h("original text [edited]"))).to.equal(false);
  });

  it("rejects duplicates, empty hashes and unknown indexes", async () => {
    await reg.storeEvidence(h("a"));
    await expect(reg.storeEvidence(h("a"))).to.be.revertedWith("Hash already stored");
    await expect(reg.storeEvidence(ethers.ZeroHash)).to.be.revertedWith("Empty hash");
    await expect(reg.getRecord(5)).to.be.revertedWith("No such record");
  });

  it("emits an event", async () => {
    await expect(reg.storeEvidence(h("b"))).to.emit(reg, "EvidenceStored");
  });
});
