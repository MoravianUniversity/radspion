/**
 * Mission data form → POST /api/missions/<slug>/submit → transmission modal.
 *
 * Wires the form on the mission page automatically; the dashboard's mission
 * overlay wires the form it lifts in via `RadspionMissionSubmit.wire(form,
 * { onSuccessOk })`, where `onSuccessOk(slug)` replaces the default
 * reload-in-place when the agent dismisses the "Data Accepted" outcome.
 */
(function () {
  "use strict";

  var Outcome = window.RadspionTransmissionOutcome;

  var INVALID_FALLBACK =
    "We received your transmission, but the recovered data does not match mission " +
    "parameters. Continue your fieldwork and submit again when you have the correct value.";

  function wireOk(outcomeEl, handler) {
    var ok = outcomeEl.querySelector(".transmission-modal__ok");
    if (ok) {
      ok.addEventListener("click", handler, { once: true });
    }
  }

  function renderSuccess(outcomeEl, newMissions, onOk) {
    var html =
      Outcome.outcomeHeaderHtml("Data", "Accepted", "success") +
      '<p class="transmission-modal__message">' +
      "Lab verification confirmed your field data. This mission is now marked as completed." +
      "</p>";

    if (newMissions.length > 0) {
      html +=
        '<p class="transmission-modal__message">' +
        "The data you recovered has produced additional missions:" +
        "</p>" +
        Outcome.missionGroupsHtml(newMissions);
    }

    html +=
      '<p class="transmission-modal__message">' +
      "Read the debrief for your after-action summary." +
      "</p>" +
      Outcome.okButton;

    outcomeEl.innerHTML = html;
    if (onOk) {
      wireOk(outcomeEl, onOk);
    } else {
      Outcome.wireOkReloadTop(outcomeEl);
    }
  }

  function renderInvalid(outcomeEl, message) {
    outcomeEl.innerHTML =
      Outcome.outcomeHeaderHtml("Verification", "Failed", "failure") +
      '<p class="transmission-modal__message">' +
      Outcome.escapeHtml(message || INVALID_FALLBACK) +
      "</p>" +
      Outcome.okButton;
  }

  function renderAlreadyDone(outcomeEl, message) {
    outcomeEl.innerHTML =
      Outcome.outcomeHeaderHtml("Previously", "Completed", "already_done") +
      '<p class="transmission-modal__message">' +
      Outcome.escapeHtml(message || "This mission is already marked complete.") +
      "</p>" +
      Outcome.okButton;
  }

  function handleSubmitResponse(response) {
    return response.json().then(function (data) {
      if (response.status === 401) {
        window.location.assign("/");
        return { outcome: "invalid", message: INVALID_FALLBACK };
      }
      if (response.status === 404) {
        return { outcome: "invalid", message: INVALID_FALLBACK };
      }
      if (!response.ok) {
        throw new Error("submit request failed");
      }
      return data;
    });
  }

  function postSubmit(slug, completionData) {
    return fetch("/api/missions/" + encodeURIComponent(slug) + "/submit", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ completion_data: completionData }),
    }).then(handleSubmitResponse);
  }

  function postSubmitFile(slug, file, onProgress) {
    return new Promise(function (resolve, reject) {
      var xhr = new XMLHttpRequest();
      xhr.open("POST", "/api/missions/" + encodeURIComponent(slug) + "/submit");
      xhr.withCredentials = true;
      xhr.upload.onprogress = function (event) {
        if (event.lengthComputable && event.total > 0) {
          onProgress(Math.round((event.loaded / event.total) * 100));
        }
      };
      xhr.onload = function () {
        var data;
        try {
          data = JSON.parse(xhr.responseText);
        } catch (error) {
          reject(error);
          return;
        }
        if (xhr.status === 401) {
          window.location.assign("/");
          resolve({ outcome: "invalid", message: INVALID_FALLBACK });
          return;
        }
        if (xhr.status === 404) {
          resolve({ outcome: "invalid", message: INVALID_FALLBACK });
          return;
        }
        if (xhr.status < 200 || xhr.status >= 300) {
          reject(new Error("submit request failed"));
          return;
        }
        onProgress(100);
        resolve(data);
      };
      xhr.onerror = function () {
        reject(new Error("submit request failed"));
      };
      var body = new FormData();
      body.append("file", file, file.name);
      xhr.send(body);
    });
  }

  // Client-side cap on attached files. The server enforces the same limit.
  var UPLOAD_MAX_BYTES = 3 * 1024 * 1024;

  function formatSize(bytes) {
    if (bytes < 1024) {
      return bytes + " B";
    }
    if (bytes < 1024 * 1024) {
      return Number((bytes / 1024).toFixed(1)) + " KB";
    }
    return Number((bytes / (1024 * 1024)).toFixed(1)) + " MB";
  }

  /**
   * "Upload file" band: choosing a file only attaches it. The upload itself
   * happens on Submit data, inside the transmission modal.
   */
  function wireUpload(form) {
    var button = form.querySelector(".recover__upload-btn");
    var fileInput = form.querySelector(".recover__upload-input");
    var status = form.querySelector(".recover__upload-status");
    var nameEl = status && status.querySelector(".recover__upload-name");
    var removeEl = status && status.querySelector(".recover__upload-remove");
    if (!button || !fileInput || !status || !nameEl || !removeEl) {
      return;
    }

    function attach(file) {
      form.radspionUploadFile = file || null;
      status.hidden = !file;
      status.classList.remove("recover__upload-status--error");
      nameEl.textContent = file ? file.name + " · " + formatSize(file.size) : "";
      button.textContent = file ? "Replace file" : "Upload file";
    }

    function refuse(message) {
      attach(null);
      status.hidden = false;
      status.classList.add("recover__upload-status--error");
      nameEl.textContent = message;
    }

    button.addEventListener("click", function () {
      fileInput.click();
    });

    removeEl.addEventListener("click", function () {
      attach(null);
      button.focus();
    });

    fileInput.addEventListener("change", function () {
      var file = fileInput.files && fileInput.files[0];
      // Reset so choosing the same file again still fires `change`.
      fileInput.value = "";
      if (!file) {
        return;
      }
      if (file.size > UPLOAD_MAX_BYTES) {
        refuse(
          file.name + " is " + formatSize(file.size) + ". Files must be " +
            formatSize(UPLOAD_MAX_BYTES) + " or smaller.",
        );
        return;
      }
      attach(file);
    });

    form.radspionClearUpload = function () {
      attach(null);
    };

    form.radspionRefuseUpload = refuse;
  }

  function wireForm(form, options) {
    options = options || {};
    if (!form || !window.RadspionTransmission) {
      return;
    }
    var slug = form.getAttribute("data-mission-slug");
    if (!slug) {
      return;
    }
    wireUpload(form);
    var onSuccessOk = options.onSuccessOk
      ? function () {
          options.onSuccessOk(slug);
        }
      : null;
    var submissionKind = form.getAttribute("data-submission-kind") || "text";

    function renderOutcome(data, outcomeEl) {
      if (data.outcome === "success") {
        renderSuccess(outcomeEl, data.new_missions || [], onSuccessOk);
        return;
      }
      if (data.outcome === "already_done") {
        renderAlreadyDone(outcomeEl, data.message);
        return;
      }
      renderInvalid(outcomeEl, data.message);
    }

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var input = form.querySelector('[name="completion_data"]');
      var file = form.radspionUploadFile || null;

      if (submissionKind === "file" && !file) {
        if (form.radspionRefuseUpload) {
          form.radspionRefuseUpload("Attach a file before submitting.");
        }
        return;
      }

      var transmission = {
        preset: window.RadspionTransmission.PRESET.COMPLETION_DATA,
        renderOutcome: renderOutcome,
      };

      if (submissionKind === "file") {
        transmission.upload = {
          name: file.name,
          run: function (onProgress) {
            return postSubmitFile(slug, file, onProgress);
          },
          failure: {
            outcome: "invalid",
            message: "The upload of " + file.name + " failed. Attach the file and try again.",
          },
        };
        transmission.request = function (result) {
          return result;
        };
      } else {
        var completionData = input ? input.value : "";
        transmission.request = function () {
          return postSubmit(slug, completionData).catch(function () {
            return { outcome: "invalid", message: INVALID_FALLBACK };
          });
        };
      }

      window.RadspionTransmission.transmit(transmission).then(function (result) {
        // A failed upload drops the attachment; a wrong answer keeps it so the
        // agent can see what was sent.
        if (file && result === transmission.upload.failure && form.radspionClearUpload) {
          form.radspionClearUpload();
        }
      });
    });
  }

  window.RadspionMissionSubmit = { wire: wireForm };

  wireForm(document.querySelector(".recovered-data-form"));
})();
