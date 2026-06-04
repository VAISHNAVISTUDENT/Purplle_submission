# AI-Assisted Development Workflow and Technology Choices

## AI-Assisted Development Process

This project was developed using a hybrid AI-assisted workflow that leveraged multiple tools for different stages of design, implementation, and debugging. Each tool was selected based on its strengths and used in a focused role throughout development.

### Claude – System Design and Architecture

Claude served as the primary engineering assistant during the design and implementation phases. Rather than using it solely for code generation, it was employed as an architectural collaborator responsible for reasoning about system design, scalability, maintainability, and trade-offs before implementation.

Key areas where Claude contributed include:

* Designing the multi-pipeline computer vision architecture consisting of:

  * Entry/Exit Monitoring
  * Floor Area Tracking
  * Billing Queue Monitoring
* Creating a shared-core design based on inheritance, allowing specialized pipelines to reuse common tracking functionality.
* Developing the `BaseTracker` abstraction to centralize ByteTrack integration and visitor-memory management.
* Designing an append-only event storage mechanism using atomic temporary-file replacement to prevent data corruption during unexpected shutdowns.
* Structuring the FastAPI backend using a layered architecture separating routes, services, and database operations.
* Designing visitor-session analytics and funnel deduplication logic.
* Defining anomaly detection strategies for queue spikes and inactivity detection.
* Designing event schemas and data transformation workflows.

Prompts were structured around engineering constraints and design objectives rather than direct implementation requests. This encouraged architecture-first reasoning before code generation.

Examples of architectural prompts included:

* Designing a privacy-preserving visitor re-identification system without facial recognition.
* Creating an OCR pipeline capable of handling variable timestamp overlays and lighting conditions.
* Building an idempotent event-ingestion API backed by MongoDB.
* Designing queue-tracking debounce mechanisms to suppress temporary detection failures.
* Developing schema transformation layers for analytics-friendly event formats.

### ChatGPT – Debugging and Environment Configuration

ChatGPT was primarily used for troubleshooting implementation issues and resolving development environment problems.

Its conversational workflow proved particularly effective for iterative debugging, where solutions could be refined quickly through multiple feedback cycles.

Notable contributions included:

* Diagnosing Docker build failures related to deprecated package names.
* Identifying that `libgl1-mesa-glx` had been replaced by `libgl1` in Debian Bookworm.
* Resolving OpenCV GUI errors in headless Docker environments.
* Explaining X11 forwarding limitations and suggesting alternative calibration approaches suitable for containerized deployments.

The rapid feedback loop made ChatGPT especially useful for runtime troubleshooting and deployment-related challenges.

### GitHub Copilot – Implementation Acceleration

GitHub Copilot was used within Visual Studio Code to accelerate repetitive coding tasks and reduce boilerplate development effort.

Typical uses included:

* Completing repetitive event-emission methods across multiple pipelines.
* Generating repetitive class structures and helper functions.
* Autocompleting Pydantic model definitions.
* Assisting with schema-driven code generation.

Copilot was primarily used as a productivity tool rather than a design tool, helping reduce implementation time for predictable coding patterns.

---

# Technology Choices

## Python 3.11

### Why Python?

Python was selected because the project combines computer vision, web services, asynchronous programming, and data processing within a single application stack.

The ecosystem provides mature libraries for all required domains:

* OpenCV for image and video processing
* Ultralytics for object detection and tracking
* FastAPI for backend services
* NumPy for numerical computation
* Motor for asynchronous MongoDB access

Python 3.11 was specifically chosen due to its significant runtime performance improvements compared to earlier versions, making it suitable for real-time and near-real-time video processing workloads.

### Alternatives Considered

**Go**

Go was evaluated for backend development because of its excellent concurrency model and low-latency performance. However, the computer vision pipeline required Python-based libraries, and introducing a second language would have increased deployment complexity without providing substantial benefits.

---

## YOLOv8 Nano

### Why YOLOv8n?

YOLOv8 Nano was selected as the object detector due to its balance between detection accuracy and computational efficiency.

Advantages include:

* Lightweight model size (~3.2 MB)
* Suitable for CPU-only deployment
* Fast inference speed
* Native integration with the Ultralytics ecosystem
* Simplified deployment within Docker containers

For CCTV analytics, where processing can occur offline or near real time, YOLOv8n provides sufficient accuracy while maintaining practical resource requirements.

### Alternatives Considered

**YOLOv8 Small/Medium**

These models offer improved accuracy but require significantly more computational resources and would reduce processing throughput on CPU-only systems.

**YOLOv5**

Although mature and widely adopted, YOLOv5 lacks some of the integrated tracking capabilities available within the YOLOv8 ecosystem.

**Detectron2 and DETR**

These architectures provide strong detection performance but are substantially heavier and unsuitable for lightweight deployment targets.

### Important Design Decision

Detection was restricted to **Class 0 (Person)** only:

```python
classes=[0]
```

This reduces false detections from:

* Shopping carts
* Bags
* Store fixtures
* Signage

and improves overall inference efficiency.

---

## ByteTrack

### Why ByteTrack?

ByteTrack was selected as the multi-object tracking solution because of its robustness in surveillance and retail-monitoring environments.

Its two-stage association process improves tracking performance under:

* Partial occlusion
* Temporary detection failures
* Crowded scenes
* Customer interactions

A major advantage is that ByteTrack relies solely on motion and bounding-box association rather than appearance embeddings.

This aligns with the project's privacy requirements because visitor tracking remains functional even when faces are blurred.

### Alternative Considered: DeepSORT

DeepSORT requires an appearance re-identification model, which:

* Depends heavily on visual features.
* Performs poorly when faces are obscured.
* Introduces additional computational overhead.

ByteTrack therefore provided a simpler and more privacy-compliant solution.

---

## OpenCV

### Why OpenCV?

OpenCV serves as the foundation for all frame-level video processing operations.

It provides:

* Video capture and decoding
* Video writing
* Image preprocessing
* Geometric operations
* Visualization and annotation tools

Its comprehensive functionality eliminates the need for multiple specialized image-processing libraries.

### OCR Preprocessing

Adaptive thresholding was selected for timestamp extraction:

```python
cv2.adaptiveThreshold(
    ...,
    cv2.ADAPTIVE_THRESH_GAUSSIAN_C
)
```

This approach performs better than global thresholding because CCTV footage often contains uneven illumination and variable background brightness.

---

## Tesseract OCR

### Why Tesseract?

Tesseract was selected for timestamp extraction because the OCR task is highly constrained:

* Fixed timestamp format
* Small text region
* Limited character set

Using Tesseract with:

* Character whitelisting
* Single-line segmentation mode (`--psm 7`)

provides reliable performance while adding minimal deployment overhead.

### Alternatives Considered

**EasyOCR**

Provides stronger general-purpose OCR performance but requires large model downloads and additional runtime dependencies.

**PaddleOCR**

Offers excellent accuracy but introduces significantly greater complexity and resource usage.

**Custom OCR Models**

Would require collection and annotation of camera-specific training data, increasing development complexity without substantial practical benefit.

### Failure Handling

When OCR confidence is insufficient, the system returns:

```json
{
  "cctv_datetime": null
}
```

rather than generating potentially incorrect timestamps.

This preserves data integrity and prevents analytics errors.

---

## FastAPI

### Why FastAPI?

FastAPI was selected as the backend framework because it combines:

* High performance
* Native asynchronous support
* Automatic validation
* Automatic OpenAPI documentation generation

The framework integrates naturally with Python type hints and Pydantic models, reducing development effort and improving API reliability.

### Alternatives Considered

**Flask**

Lightweight but synchronous by default and requires additional extensions for validation and documentation.

**Django**

Provides many features unnecessary for this project, including templates, ORM abstractions, and administration interfaces.

**Express.js and Go Gin**

Although performant, they would require introducing a second programming language into a Python-centric system.

---

## MongoDB

### Why MongoDB?

MongoDB was chosen because the analytics event schema varies between pipeline types and contains multiple optional fields.

Document-oriented storage provides a natural representation for these events without requiring sparse relational tables.

Advantages include:

* Flexible schema design
* Efficient storage of optional fields
* Powerful aggregation framework
* Seamless JSON integration

### Alternative Considered: PostgreSQL

PostgreSQL with JSONB support was considered a strong alternative. However, MongoDB's document model more naturally matched the event-driven architecture and simplified aggregation query development.

### Index Strategy

The following compound indexes were created:

```text
(store_id, timestamp)
(store_id, event_type)
```

These indexes optimize common analytics queries such as:

* Events for a store within a date range
* Events filtered by event type
* Daily analytics aggregations

---

## Pydantic

### Why Pydantic?

Pydantic provides schema validation for all inbound API requests.

Every event submitted to the ingestion endpoint is validated before database insertion, ensuring:

* Correct data types
* Required field presence
* Consistent schema enforcement
* Structured validation errors

This validation layer prevents malformed events from entering the analytics pipeline and improves overall system reliability.

---

## Summary

The final technology stack was selected to balance:

* Deployment simplicity
* Privacy compliance
* Computational efficiency
* Development productivity
* Analytics flexibility

The combination of Python, YOLOv8 Nano, ByteTrack, OpenCV, Tesseract, FastAPI, MongoDB, and Pydantic provides an end-to-end solution capable of performing retail analytics on CCTV footage while remaining lightweight enough for CPU-based deployment and containerized execution.
