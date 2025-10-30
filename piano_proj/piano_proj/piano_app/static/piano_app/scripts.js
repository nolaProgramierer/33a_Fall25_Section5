document.addEventListener('DOMContentLoaded', () => {

    // Show/hide error message
    const showVoteErrorMsg = (msg, id) => {
        const msgDiv = document.querySelector(`.vote-msg[data-piano="${id}"]`);
        msgDiv.textContent = msg;
        msgDiv.style.display = "block";

        setTimeout(() => {
            msgDiv.style.display = "none";
        }, 2500)
    }

    
    document.querySelectorAll(".vote-btn").forEach((btn) => {
        btn.addEventListener("click", async (event) => {

            const button = event.currentTarget;

            // If user tries to click disabled button
            if (button.classList.contains("disabled-button")) {
                alert("You already voted this way")
                return
            }
    
            const pianoId = btn.dataset.piano;
            const voteValue = Number(btn.dataset.vote);
            const token = document.querySelector('[name="csrfmiddlewaretoken"]').value;

            if (!token) {
                console.log("Missing CSRF token");
                return
            }
    
            try {
                const response = await fetch(`/pianos/vote/${pianoId}`, {
                    method: "PUT",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": token,
                    },
                    body: JSON.stringify({
                        vote_type: voteValue,
                    })
                });

                const data = await response.json();

                if (!response.ok || data.error) {
                   alert(data.error || `Request failed with status ${response.status}`);
                   return
                }
    
                const voteDisplay = document.querySelector(`.vote-num[data-piano="${pianoId}"]`);
                // Update vote count
                if (voteDisplay) voteDisplay.textContent = data.vote_count ?? "-";

                toggleVoteButton(data, pianoId);  
    
            } catch (err) {
                console.error("Vote request error: ", err);
                alert("A network error occurred while processing your vote.")
            }
    
        });
    }); // Vote button query selector


    // Disable vote button according to returned response
    function toggleVoteButton(data, id) {
        // Select upvote and downvote buttons
        const upVoteBtn = document.querySelector(`.vote-btn[data-piano="${id}"][data-vote="1"]`);
        const downVoteBtn = document.querySelector(`.vote-btn[data-piano="${id}"][data-vote="-1"]`);

        if (data.vote_type === 1) {
            upVoteBtn.classList.add("disabled-button");
            downVoteBtn.classList.remove("disabled-button");
        } 
        else {
            upVoteBtn.classList.remove("disabled-button");
            downVoteBtn.classList.add("disabled-button");
        }
    }
    

   // Delete piano
    const deleteLinks = document.querySelectorAll('.piano_delete_links');
    const csrf_token = document.querySelector('input[name="csrfmiddlewaretoken"]').value;
        // Message for successful piano delete
    
    const deleteSuccessMsg = (brand, msg) => {
        const msgDiv = document.querySelector("#delete-message");
        msgDiv.textContent = `${brand}: ${msg}`;
        }

    deleteLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();

            const confirmation = confirm("Are you really sure you want to delete this wonderful piano?")

            if (confirmation) {
                // Get the URL from the dataset
                const url = e.currentTarget.dataset.url;
                // Find the parent card element
                const pianoCard = e.currentTarget.closest('.col-6');

                fetch (url, {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': csrf_token,
                        'Content-Type': 'application/json'
                    }
                })
                .then(response => {
                    if (!response.ok) throw new Error("Server response error")
                    return response.json()
                })
                .then(data => {
                    if (data.error) throw new Error(data.error)
                    pianoCard.remove();
                    deleteSuccessMsg(data.brand, data.message);
                })
                .catch(err => console.error("Error: ", err))
            }
        })
    })

    console.log("DOMContentLoaded");
});
// End DOMContentLoaded

