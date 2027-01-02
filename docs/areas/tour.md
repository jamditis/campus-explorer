# Tour

## Tour

Tour per stop: emit `place`, ask for its tiles and for what the camera sees there and at the next stop (`world.foresee`), fly with `land` (`by: 'tour'`, so the owner's own moves keep the view), hold (circle 7 s, or 5 s still with reduced motion), next (`viewer/tour.js:88-99`). `app.flyTo` with `land` resolves after the landing step, so the hold starts with the camera already landed. With no stops loaded it shows a toast and stays off (`:109`).
