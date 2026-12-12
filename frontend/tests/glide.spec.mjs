import { test, expect } from '@playwright/test'

test('both soles stay on the folding map through a banked turn and back on the hill after landing', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { Scene, Vector3, Matrix4 } = await import('./vendor/three.module.min.js')
    const { createGuide, RUN } = await import('./js/guide.js')
    const { ground } = await import('./js/grade.js')
    const scene = new Scene()
    const { person, ready, plant, animate } = createGuide(scene)
    await ready
    const ride = person.getObjectByName('Ride')
    const board = ride.getObjectByName('Glider')
    const boots = []
    person.traverse(part => {
      if (part.isMesh && part.userData.name?.startsWith('Boot')) boots.push(part)
    })
    const inverse = new Matrix4(), point = new Vector3()
    let clearance = 1, contact = 0, prior = 0, step = 0, left = 0, right = 0
    const x = -228, z = 171, hill = ground(x,z)
    person.position.set(x, hill + .057, z)
    function sample(speed, turn = 0) {
      const amount = animate(speed, 1/60, false, turn)
      step = Math.max(step, Math.abs(prior - amount))
      prior = amount
      person.rotation.y += turn/60
      plant(hill)
      scene.updateMatrixWorld(true)
      inverse.copy(ride.matrixWorld).invert()
      for (const boot of boots) {
        let sole = Infinity
        const positions = boot.geometry.attributes.position
        for (let i = 0; i < positions.count; i++) {
          point.fromBufferAttribute(positions, i).applyMatrix4(boot.matrixWorld)
          clearance = Math.min(clearance, point.y - ground(point.x,point.z) - .057)
          sole = Math.min(sole, point.applyMatrix4(inverse).y)
        }
        if (amount > .9999) contact = Math.max(contact, Math.abs(sole))
      }
      return ride.parent.rotation.z
    }
    for (let i=0; i<30; i++) sample(RUN)
    const hidden = !board.visible
    for (let i=0; i<120; i++) left = Math.min(left, sample(17, 1.21))
    const unfolded = board.visible && board.scale.x > .9999
    for (let i=0; i<120; i++) right = Math.max(right, sample(17, -1.21))
    for (let i=0; i<80; i++) sample(i < 37 ? RUN : 0)
    return { boots: boots.length, hidden, unfolded, folded: !board.visible, clearance, contact, step, left, right }
  })
  expect(result).toMatchObject({ boots: 2, hidden: true, unfolded: true, folded: true })
  expect(result.clearance).toBeGreaterThan(-.003)
  expect(result.contact).toBeLessThan(.001)
  expect(result.step).toBeLessThan(.08)
  expect(result.left).toBeLessThan(-.12)
  expect(result.right).toBeGreaterThan(.12)
})
