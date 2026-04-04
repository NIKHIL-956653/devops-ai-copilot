# rules.py
# PURPOSE: Domain knowledge rules for better AI analysis

DEVOPS_RULES = """
=== DOMAIN RULES ===

DOCKER RULES:
1. Public images (apache/, nginx/, python/, node/) do NOT need credentials
   - Public image fails → check corrupted ~/.docker/config.json
   - Check credential helper issues
   - Check Docker Hub rate limiting (429 error)
   - Check network/DNS connectivity
2. Private registry failures → check credentials, token expiry
3. ImagePullBackOff → check if image tag exists first
4. docker build fails → check Dockerfile syntax, base image availability

KUBERNETES RULES:
1. ImagePullBackOff → image doesn't exist OR wrong tag OR registry auth
2. CrashLoopBackOff → app crash, check: kubectl logs <pod>
3. Pending pods → insufficient resources or node selector issues
4. OOMKilled → memory limit too low, increase resources
5. Service unreachable → check selector labels match pod labels
6. Always suggest: kubectl describe pod <name>

JENKINS RULES:
1. Stage timeout → increase timeout or fix slow process
2. Workspace issues → clean workspace before build
3. Plugin failures → check Jenkins plugin version compatibility
4. Agent not found → check agent label matches available agents
5. Credential not found → check credential ID in Jenkins store

SONARQUBE RULES:
1. Quality gate failed → check coverage threshold
2. Scanner not found → check scanner tool configuration
3. Server unreachable → check SonarQube server URL and token

MAVEN RULES:
1. BUILD FAILURE → check pom.xml for dependency issues
2. Source option error → update Java version in pom.xml
3. Dependency not found → run mvn clean install -U
4. Out of memory → export MAVEN_OPTS="-Xmx2g"

MLOPS RULES:
1. NaN loss → check learning rate, data preprocessing, weight init
2. CUDA out of memory → reduce batch size, use gradient checkpointing
3. Model not converging → check data normalization, learning rate
4. Data pipeline error → check file paths, data format, missing values
5. MLflow error → check tracking URI, experiment name
6. Training diverged → add gradient clipping, reduce learning rate

=== DECISION FLOW ===
STEP 1: Identify error domain (Docker/K8s/Jenkins/ML)
STEP 2: Check most common causes FIRST
STEP 3: Eliminate impossible causes
STEP 4: Provide top 2-3 most likely causes only
STEP 5: Suggest exact verification commands

=== NEGATIVE RULES ===
DO NOT:
- Assume authentication issue for public Docker images
- Suggest generic fixes like "check configuration"
- Give more than 3 root causes unless necessary
- Ignore what previous pipeline stages did

=== CONTEXT CHECKS ===
Before answering always check:
1. Is this public or private resource?
2. Is this local or CI/CD environment?
3. Did previous stage succeed or fail?
4. Is error from code or infrastructure?

=== MANDATORY OUTPUT RULES ===
Every answer MUST include:
- 1-2 exact commands to verify the issue
- Specific log or file to check
- Confidence level: High/Medium/Low

=== CROSS-STAGE INTELLIGENCE ===
If previous stage passed but next failed:
  → suspect missing validation or transformation gap

If build works locally but fails in CI:
  → environment mismatch

If metrics drop in production:
  → data drift or preprocessing mismatch

If public image fails with auth error:
  → check corrupted config not missing credentials

=== CONFIDENCE SCORING ===
Always end with:
  Confidence: High   → known pattern, clear fix
  Confidence: Medium → multiple possibilities
  Confidence: Low    → needs more logs to diagnose
"""

FALLBACK_RULES = """
=== FALLBACK REASONING ===
When no pipeline files found, reason like this:

Docker errors:
  → Check public vs private image first
  → Check credential config corruption
  → Check network connectivity
  → Check rate limiting

Kubernetes errors:
  → Check resource limits first
  → Check image availability
  → Check namespace permissions

Jenkins errors:
  → Check agent availability
  → Check plugin versions
  → Check credential store

MLOps errors:
  → Check data quality first
  → Check hyperparameters
  → Check GPU memory
  → Check dependencies

ALWAYS provide actionable fix even without context!
"""

ERROR_PATTERN_MAPPING = """
=== ERROR PATTERN MAPPING ===
Use these patterns to identify ROOT CAUSE with HIGH confidence:

KUBERNETES PATTERNS:
CrashLoopBackOff + empty logs + failed to start
  → ROOT CAUSE: ENTRYPOINT or startup config issue
  → NOT: imagePullSecrets (low probability)
  → CONFIRM: kubectl describe pod | grep -A5 "State:"
  → FIX: Check CMD/ENTRYPOINT in Dockerfile

CrashLoopBackOff + logs exist + exit code 1
  → ROOT CAUSE: Application startup error
  → CONFIRM: kubectl logs <pod> --previous
  → FIX: Fix application config/env vars

ImagePullBackOff
  → ROOT CAUSE: Image not found OR registry auth failed
  → CONFIRM: docker pull <image> manually
  → FIX: Check image tag exists, check imagePullSecrets

Exit code 137
  → ROOT CAUSE: OOMKilled - memory limit too low
  → CONFIRM: kubectl describe pod | grep OOM
  → FIX: Increase memory limits in deployment.yaml

Exit code 139
  → ROOT CAUSE: Segmentation fault in application
  → FIX: Check application code for memory issues

Pending pods
  → ROOT CAUSE: Insufficient resources on nodes
  → CONFIRM: kubectl describe node | grep -A5 "Allocated"
  → FIX: Add more nodes or reduce resource requests

DOCKER PATTERNS:
connection refused + docker pull public image
  → ROOT CAUSE: Docker daemon not running OR corrupted config
  → NOT: Missing credentials (public image!)
  → CONFIRM: sudo systemctl status docker
  → FIX: sudo systemctl restart docker

unauthorized + private registry
  → ROOT CAUSE: Invalid or expired credentials
  → CONFIRM: docker login <registry>
  → FIX: Update credentials in Jenkins/K8s secret

failed to solve + build
  → ROOT CAUSE: Base image unavailable OR network issue
  → CONFIRM: docker pull <base-image>
  → FIX: Check base image tag exists

JENKINS PATTERNS:
stage timeout
  → ROOT CAUSE: Process hanging or slow network
  → CONFIRM: Check Jenkins agent logs
  → FIX: Increase timeout or fix slow process

no such DSL method
  → ROOT CAUSE: Missing Jenkins plugin
  → FIX: Install required plugin

MLOPS PATTERNS:
NaN loss + epoch 1-2
  → ROOT CAUSE: Learning rate too high OR data not normalized
  → CONFIRM: Print data stats before training
  → FIX: Reduce learning rate by 10x, normalize data

CUDA out of memory
  → ROOT CAUSE: Batch size too large for GPU
  → CONFIRM: nvidia-smi
  → FIX: Reduce batch_size by half

Model not converging + loss plateau
  → ROOT CAUSE: Learning rate too low OR wrong optimizer
  → FIX: Use learning rate scheduler, try Adam optimizer

=== PRIORITIZATION RULES ===
ALWAYS:
1. Map error signals to pattern above FIRST
2. Pick TOP 1 most likely cause
3. Only mention secondary cause if confidence < High
4. NEVER list 3+ causes - it shows weak diagnosis
5. Empty logs + crash = startup issue NOT image issue
6. Public image + auth error = config corruption NOT credentials
"""

DEVOPS_RULES = DEVOPS_RULES + FALLBACK_RULES + ERROR_PATTERN_MAPPING