# DynNav Ubuntu runner

Use a dedicated Ubuntu 24.04 x86-64 virtual machine or machine with no personal files, credentials or unrelated workloads. Repository writers can modify workflows and target a repository runner; the main-only routing policy is not a security boundary. Never run untrusted contributions on this persistent host.

1. In repository Settings > Actions > Runners, choose New self-hosted runner, Linux x64. Follow GitHub's current download and configuration instructions as a dedicated non-root account. Set runner name dynnav-ubuntu and additional label dynnav. Keep the registration token private.
2. Install Git, curl, build tools, Python dependencies and Docker. For ROS container jobs the service account needs Docker access, which is effectively root-equivalent. Restrict the machine accordingly.
3. Configure a writable persistent RUNNER_TOOL_CACHE directory for the service account before starting the runner. Ensure setup-python supports the installed OS and can download Python 3.10, 3.11, 3.12; setup-node must be able to download Node 22.
4. In the runner directory install and start the service with sudo ./svc.sh install and sudo ./svc.sh start. Verify Idle in repository Settings > Actions > Runners.
5. In Settings > Secrets and variables > Actions > Variables create repository variable DYNNAV_SELF_HOSTED with value true. Only enable once the runner is registered and ready.
6. Dispatch CI, Documentation integrity and C01-C26 experiment suite against main. The independent matrix, exhaustive audit and Streamlit Dashboard also support the same routing. A single runner executes jobs sequentially. Other workflows and PR checks continue to use hosted runners. To revert, set the variable to false or remove it.

Use the runner only for reviewed trusted main code. Keep the VM updated, do not store production credentials on it, and remove the runner if the machine is retired. Vercel deployment limits are separate. No check is marked passing by this change; actual execution is required.
