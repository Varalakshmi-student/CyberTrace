// Deploys EvidenceRegistry to the running local node and writes contracts/deployment.json (address + ABI) for the backend.
const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  const Factory = await hre.ethers.getContractFactory("EvidenceRegistry");
  const contract = await Factory.deploy();
  await contract.waitForDeployment();
  const address = await contract.getAddress();
  const artifact = await hre.artifacts.readArtifact("EvidenceRegistry");
  fs.writeFileSync(
    path.join(__dirname, "..", "deployment.json"),
    JSON.stringify({ address, abi: artifact.abi, network: hre.network.name }, null, 2)
  );
  console.log("EvidenceRegistry deployed to", address);
}

main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
