// Renderer creation happens before the scene and its other error handlers exist.
export function createStartupRenderer(create, doc, retry) {
  try {
    return create();
  } catch (error) {
    const get = id => doc.getElementById(id);
    for (const child of doc.body.children) {
      if (!['load', 'error', 'toast'].includes(child.id)) child.inert = true;
    }
    get('load').classList.add('failed');
    get('load-text').textContent = 'The campus did not open.';
    get('error-text').textContent = 'This browser couldn’t start WebGL. Try again, or open the campus in another browser.';
    get('retry').onclick = retry;
    get('error').hidden = false;
    get('retry').focus();
    // Keep the original cause and stop the viewer from starting without a renderer.
    throw error;
  }
}
